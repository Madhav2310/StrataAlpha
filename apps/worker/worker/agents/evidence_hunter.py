"""Evidence Hunter Agent.



Retrieves supporting and contradicting evidence for a thesis across filings,

transcripts, and news using hybrid search + LLM classification.



For each company in the universe:

1. Build query set from thesis KPI conditions and themes

2. Run hybrid search (vector + keyword + metadata filters)

3. Classify each chunk as pro/contra/neutral

4. Return ranked evidence items

"""



import json

import logging

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model, get_embedding_model

from packages.retrieval.strata_retrieval.hybrid_search import (

    RetrievalFilter,

    RetrievalResult,

    hybrid_search,

)

from packages.retrieval.strata_retrieval.filters import filters_from_thesis_schema



logger = logging.getLogger(__name__)



CLASSIFICATION_PROMPT = """You are a financial evidence classifier. Given a thesis condition and a text chunk from a financial document, classify the chunk's relationship to the thesis condition.



Thesis condition: {condition}



Document chunk:

---

{chunk_text}

---



Classify as one of:

- "pro": The chunk supports or confirms the thesis condition

- "contra": The chunk contradicts or weakens the thesis condition

- "neutral": The chunk is related but neither supports nor contradicts



Also extract a one-sentence claim summarizing what this chunk says about the condition.



Return JSON: {{"role": "pro"|"contra"|"neutral", "claim": "...", "confidence": 0.0-1.0}}"""





class EvidenceHunterInput(BaseModel):

    """Input contract for the Evidence Hunter agent."""



    thesis_run_id: str

    thesis_schema: dict[str, Any]

    company_ids: list[str]

    time_range: dict[str, str] | None = None

    retrieval_budget_per_company: int = 12





class RetrievedEvidence(BaseModel):

    """A single evidence item produced by the hunter."""



    company_id: str

    document_id: str | None = None

    chunk_id: str | None = None

    section_label: str | None = None

    role: str  # pro, contra, neutral

    theme: str

    claim: str

    score: float

    chunk_text: str = ""





class EvidenceHunterOutput(BaseModel):

    """Output contract for the Evidence Hunter agent."""



    evidence_items: list[RetrievedEvidence] = Field(default_factory=list)

    companies_processed: int = 0

    total_chunks_evaluated: int = 0

    model_name: str = ""

    latency_ms: int = 0





async def classify_chunk(

    chunk_text: str,

    condition: str,

    llm: Any,

) -> dict[str, Any]:

    """Classify a single chunk against a thesis condition."""

    prompt = CLASSIFICATION_PROMPT.format(condition=condition, chunk_text=chunk_text[:2000])



    messages = [{"role": "user", "content": prompt}]

    response = await llm.ainvoke(messages)

    raw = response.content.strip()



    # Parse JSON

    if raw.startswith("```"):

        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]



    try:

        result = json.loads(raw)

    except json.JSONDecodeError:

        result = {"role": "neutral", "claim": "", "confidence": 0.0}



    return result





async def _build_search_queries(thesis_schema: dict) -> list[str]:

    """Build search query strings from thesis schema conditions."""

    queries: list[str] = []



    kpi_conditions = thesis_schema.get("kpi_conditions", [])

    risk_flags = thesis_schema.get("risk_flags", [])

    entities = thesis_schema.get("entities", [])



    # Build queries from KPI conditions

    for cond in kpi_conditions:

        name = cond.get("name", "")

        trend = cond.get("trend", "")

        operator = cond.get("operator", "")

        query = f"{name} {trend} {operator}".strip()

        if query:

            queries.append(query)



    # Build queries from risk flags

    for flag in risk_flags:

        queries.append(flag)



    # Fallback: use entity names

    if not queries:

        for entity in entities:

            queries.append(f"{entity} financial performance revenue growth")



    # Ultimate fallback

    if not queries:

        queries = ["revenue growth margins financial performance"]



    return queries





async def run_evidence_hunter(

    input_data: EvidenceHunterInput,

    db_session=None,

) -> EvidenceHunterOutput:

    """Execute the evidence hunter agent with hybrid retrieval.



    For each company, runs hybrid search queries derived from the thesis

    schema, then classifies retrieved chunks as pro/contra/neutral evidence.



    Args:

        input_data: Thesis schema, company IDs, and retrieval parameters.

        db_session: Async SQLAlchemy session for database queries.



    Returns:

        Classified evidence items with roles and claims.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.fast, temperature=0.0)

    embedding_model = get_embedding_model()



    # Build search queries from thesis schema

    search_queries = await _build_search_queries(input_data.thesis_schema)



    evidence_items: list[RetrievedEvidence] = []

    total_chunks = 0



    # If no DB session, return empty (structural mode)

    if db_session is None:

        elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

        return EvidenceHunterOutput(

            evidence_items=[],

            companies_processed=len(input_data.company_ids),

            total_chunks_evaluated=0,

            model_name=llm.model_name,

            latency_ms=elapsed_ms,

        )



    # Process each company

    for company_id in input_data.company_ids:

        company_evidence: list[RetrievedEvidence] = []



        # Build filters for this company

        retrieval_filter = filters_from_thesis_schema(

            thesis_schema=input_data.thesis_schema,

            company_id=company_id,

        )



        # Run each search query

        for query_text in search_queries:

            # Generate query embedding

            try:

                query_embedding = await embedding_model.aembed_query(query_text)

            except Exception as e:

                logger.warning(f"Failed to embed query '{query_text}': {e}")

                continue



            # Run hybrid search

            search_response = await hybrid_search(

                session=db_session,

                query_embedding=query_embedding,

                query_text=query_text,

                filters=retrieval_filter,

                top_k=input_data.retrieval_budget_per_company,

                min_similarity=0.3,

            )



            # Classify each retrieved chunk

            for result in search_response.results:

                total_chunks += 1



                # Classify with LLM

                classification = await classify_chunk(

                    chunk_text=result.text,

                    condition=query_text,

                    llm=llm,

                )



                company_evidence.append(

                    RetrievedEvidence(

                        company_id=company_id,

                        document_id=result.document_id,

                        chunk_id=result.chunk_id,

                        section_label=result.section_label,

                        role=classification.get("role", "neutral"),

                        theme=query_text,

                        claim=classification.get("claim", ""),

                        score=result.similarity * classification.get("confidence", 0.5),

                        chunk_text=result.text[:500],

                    )

                )



        # Sort by score and take top N per company

        company_evidence.sort(key=lambda x: x.score, reverse=True)

        evidence_items.extend(company_evidence[: input_data.retrieval_budget_per_company])



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return EvidenceHunterOutput(

        evidence_items=evidence_items,

        companies_processed=len(input_data.company_ids),

        total_chunks_evaluated=total_chunks,

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


