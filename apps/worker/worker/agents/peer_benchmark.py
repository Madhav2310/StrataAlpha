"""Peer Benchmark Agent — compares a target company against peers across KPIs and disclosures.



For a given thesis and set of companies:

1. Identify metrics/KPIs from the thesis schema

2. Retrieve relevant disclosure sections for target and peers

3. Compare language, emphasis, and disclosed metrics

4. Produce a structured benchmark report with rankings and flags

"""



import json

import logging

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model, get_embedding_model

from packages.retrieval.strata_retrieval.hybrid_search import (

    RetrievalFilter,

    hybrid_search,

)



logger = logging.getLogger(__name__)



COMPARISON_PROMPT = """You are a financial analyst performing peer comparison. Given disclosure excerpts from a target company and its peers for the same metric/topic, produce a structured comparison.



METRIC/TOPIC: {metric}



TARGET COMPANY ({target_id}) DISCLOSURE:

---

{target_text}

---



PEER DISCLOSURES:

{peer_texts}



Analyze and return JSON:

{{

  "metric": "{metric}",

  "target_summary": "1-2 sentence summary of target's position",

  "peer_summaries": {{

    "peer_id": "1-2 sentence summary"

  }},

  "target_rank": 1-N (where 1 is best position),

  "total_peers": N,

  "differentiation": "what makes target stand out (positive or negative)",

  "flags": ["any notable differences, concerns, or advantages"]

}}"""





class PeerBenchmarkInput(BaseModel):

    """Input contract for the Peer Benchmark Agent."""



    target_company_id: str

    peer_company_ids: list[str]

    metrics: list[str]  # KPIs/topics to compare

    thesis_run_id: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    section_labels: list[str] = Field(

        default_factory=lambda: ["mda", "risk_factors", "business"]

    )





class MetricComparison(BaseModel):

    """Comparison result for a single metric across target and peers."""



    metric: str

    target_summary: str = ""

    peer_summaries: dict[str, str] = Field(default_factory=dict)

    target_rank: int = 0

    total_peers: int = 0

    differentiation: str = ""

    flags: list[str] = Field(default_factory=list)





class PeerBenchmarkOutput(BaseModel):

    """Output contract for the Peer Benchmark Agent."""



    target_company_id: str

    peer_company_ids: list[str] = Field(default_factory=list)

    comparisons: list[MetricComparison] = Field(default_factory=list)

    overall_position: str = ""  # "leader", "inline", "laggard"

    key_advantages: list[str] = Field(default_factory=list)

    key_risks: list[str] = Field(default_factory=list)

    model_name: str = ""

    latency_ms: int = 0





async def _retrieve_disclosure(

    company_id: str,

    metric: str,

    section_labels: list[str],

    embedding_model: Any,

    db_session: Any,

) -> str:

    """Retrieve relevant disclosure text for a company and metric."""

    try:

        query_embedding = await embedding_model.aembed_query(metric)

    except Exception as e:

        logger.warning(f"Failed to embed query for metric '{metric}': {e}")

        return ""



    filters = RetrievalFilter(

        company_id=company_id,

        section_labels=section_labels if section_labels else None,

    )



    search_response = await hybrid_search(

        session=db_session,

        query_embedding=query_embedding,

        query_text=metric,

        filters=filters,

        top_k=3,

        min_similarity=0.25,

    )



    if not search_response.results:

        return ""



    # Combine top chunks into a single text block

    texts = [r.text for r in search_response.results]

    return "\n\n".join(texts)[:3000]  # Cap at 3000 chars for prompt space





async def run_peer_benchmark(

    input_data: PeerBenchmarkInput,

    db_session=None,

) -> PeerBenchmarkOutput:

    """Execute the peer benchmark agent.



    For each metric, retrieves relevant disclosures from target and peers,

    then uses LLM to produce structured comparisons.



    Args:

        input_data: Target company, peers, metrics to compare.

        db_session: Async SQLAlchemy session for retrieval queries.



    Returns:

        Benchmark report with rankings, flags, and position assessment.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.frontier, temperature=0.0)

    embedding_model = get_embedding_model()



    all_company_ids = [input_data.target_company_id] + input_data.peer_company_ids



    # If no DB session, return structural output

    if db_session is None:

        elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

        return PeerBenchmarkOutput(

            target_company_id=input_data.target_company_id,

            peer_company_ids=input_data.peer_company_ids,

            overall_position="unknown",

            model_name=llm.model_name,

            latency_ms=elapsed_ms,

        )



    comparisons: list[MetricComparison] = []



    for metric in input_data.metrics:

        # Retrieve disclosure for target

        target_text = await _retrieve_disclosure(

            input_data.target_company_id,

            metric,

            input_data.section_labels,

            embedding_model,

            db_session,

        )



        # Retrieve disclosures for peers

        peer_texts_map: dict[str, str] = {}

        for peer_id in input_data.peer_company_ids:

            peer_text = await _retrieve_disclosure(

                peer_id,

                metric,

                input_data.section_labels,

                embedding_model,

                db_session,

            )

            if peer_text:

                peer_texts_map[peer_id] = peer_text



        # Skip if no disclosures found

        if not target_text and not peer_texts_map:

            comparisons.append(MetricComparison(

                metric=metric,

                flags=["No disclosure data found for target or peers"],

            ))

            continue



        # Format peer texts for prompt

        peer_texts_formatted = ""

        for peer_id, text in peer_texts_map.items():

            peer_texts_formatted += f"\nPEER ({peer_id}):\n{text}\n"



        if not peer_texts_formatted:

            peer_texts_formatted = "No peer disclosure data available."



        # LLM comparison

        prompt = COMPARISON_PROMPT.format(

            metric=metric,

            target_id=input_data.target_company_id,

            target_text=target_text or "No disclosure data found.",

            peer_texts=peer_texts_formatted,

        )



        messages = [{"role": "user", "content": prompt}]



        try:

            response = await llm.ainvoke(messages)

            raw = response.content.strip()



            if raw.startswith("```"):

                raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]



            comparison_data = json.loads(raw)



            comparisons.append(MetricComparison(

                metric=comparison_data.get("metric", metric),

                target_summary=comparison_data.get("target_summary", ""),

                peer_summaries=comparison_data.get("peer_summaries", {}),

                target_rank=comparison_data.get("target_rank", 0),

                total_peers=comparison_data.get("total_peers", len(all_company_ids)),

                differentiation=comparison_data.get("differentiation", ""),

                flags=comparison_data.get("flags", []),

            ))

        except (json.JSONDecodeError, Exception) as e:

            logger.warning(f"Failed to compare metric '{metric}': {e}")

            comparisons.append(MetricComparison(

                metric=metric,

                flags=[f"Comparison failed: {str(e)[:100]}"],

            ))



    # Derive overall position from rankings

    ranks = [c.target_rank for c in comparisons if c.target_rank > 0]

    if ranks:

        avg_rank = sum(ranks) / len(ranks)

        total = max(c.total_peers for c in comparisons if c.total_peers > 0) if ranks else 1

        if avg_rank <= total * 0.33:

            overall_position = "leader"

        elif avg_rank <= total * 0.66:

            overall_position = "inline"

        else:

            overall_position = "laggard"

    else:

        overall_position = "unknown"



    # Collect advantages and risks

    key_advantages = []

    key_risks = []

    for comp in comparisons:

        if comp.target_rank == 1 and comp.differentiation:

            key_advantages.append(f"{comp.metric}: {comp.differentiation}")

        elif comp.target_rank > 0 and comp.target_rank == comp.total_peers:

            key_risks.append(f"{comp.metric}: {comp.differentiation}")

        for flag in comp.flags:

            if "risk" in flag.lower() or "concern" in flag.lower() or "lag" in flag.lower():

                key_risks.append(flag)



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return PeerBenchmarkOutput(

        target_company_id=input_data.target_company_id,

        peer_company_ids=input_data.peer_company_ids,

        comparisons=comparisons,

        overall_position=overall_position,

        key_advantages=key_advantages[:5],

        key_risks=key_risks[:5],

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


