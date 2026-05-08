"""Memo Synthesizer Agent.



Assembles structured evidence, thesis schema, and diagnostics into a

readable, cited investment research memo.



Output follows a rigid template:

1. Title & Thesis Statement

2. Setup & Universe

3. Key Positives (with citations)

4. Key Negatives (with citations)

5. Portfolio Impact

6. Actions: Buy/Watch/Defer/Add/Trim

7. Risks & Open Questions

"""



import json

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model



SYSTEM_PROMPT = """You are a senior equity research analyst writing an investment memo. You produce clear, structured, well-cited research notes.



Your output MUST follow this exact structure:



# [Title]



## Thesis

[One-paragraph thesis statement]



## Setup & Universe

[Context: what market, sector, time horizon; which companies are being evaluated]



## Key Positives

[Bulleted list of supporting evidence. Each bullet MUST include a citation marker like [1], [2], etc.]



## Key Negatives

[Bulleted list of contradicting/risk evidence. Each bullet MUST include a citation marker.]



## Portfolio Impact

[How this thesis affects an existing portfolio, if applicable. Concentration, exposure, drift.]



## Actions

[For each company: Buy / Watch / Defer / Add / Trim with brief rationale]



## Risks & Open Questions

[What could invalidate this thesis. What evidence is missing.]



---

## Citations

[Numbered list mapping citation markers to source documents]



RULES:

- Every factual claim MUST have a citation marker

- Be direct and analytical, not verbose

- Use specific numbers and data points from evidence

- Do not hallucinate data — only cite what is provided

- If evidence is thin, say so explicitly

"""





class MemoSynthesizerInput(BaseModel):

    """Input contract for Memo Synthesizer."""



    thesis_run_id: str

    thesis_title: str

    thesis_text: str

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    evidence_items: list[dict[str, Any]] = Field(default_factory=list)

    portfolio_context: dict[str, Any] | None = None

    output_style: str = "standard"  # short, standard, detailed





class MemoSynthesizerOutput(BaseModel):

    """Output contract for Memo Synthesizer."""



    title: str

    summary: str

    content_markdown: str

    content_json: dict[str, Any] = Field(default_factory=dict)

    citations: list[dict[str, Any]] = Field(default_factory=list)

    model_name: str = ""

    latency_ms: int = 0





def _format_evidence_for_prompt(evidence_items: list[dict[str, Any]]) -> str:

    """Format evidence items into a numbered list for the LLM prompt."""

    if not evidence_items:

        return "No evidence items available."



    lines = []

    for i, item in enumerate(evidence_items, 1):

        role = item.get("role", "neutral")

        theme = item.get("theme", "general")

        claim = item.get("claim", "")

        chunk_text = item.get("chunk_text", "")[:500]

        company_id = item.get("company_id", "unknown")



        lines.append(

            f"[{i}] ({role.upper()}) Theme: {theme} | Company: {company_id}\n"

            f"    Claim: {claim}\n"

            f"    Source text: {chunk_text}"

        )



    return "\n\n".join(lines)





async def run_memo_synthesizer(input_data: MemoSynthesizerInput) -> MemoSynthesizerOutput:

    """Execute the memo synthesizer agent.



    Args:

        input_data: Thesis context, evidence items, portfolio info.



    Returns:

        Structured memo with markdown content and citation mappings.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.frontier, temperature=0.2)



    # Format evidence

    evidence_text = _format_evidence_for_prompt(input_data.evidence_items)



    # Build user prompt

    user_content = f"""Write an investment research memo for the following thesis.



THESIS TITLE: {input_data.thesis_title}



THESIS TEXT:

{input_data.thesis_text}



STRUCTURED SCHEMA:

{json.dumps(input_data.thesis_schema, indent=2)}



EVIDENCE ({len(input_data.evidence_items)} items):

{evidence_text}



{"PORTFOLIO CONTEXT:" + json.dumps(input_data.portfolio_context, indent=2) if input_data.portfolio_context else "No portfolio context."}



Output style: {input_data.output_style}



Write the memo now."""



    messages = [

        {"role": "system", "content": SYSTEM_PROMPT},

        {"role": "user", "content": user_content},

    ]



    response = await llm.ainvoke(messages)

    memo_markdown = response.content.strip()



    # Extract title from first heading

    title = input_data.thesis_title

    for line in memo_markdown.split("\n"):

        if line.startswith("# "):

            title = line.lstrip("# ").strip()

            break



    # Build summary (first paragraph after thesis heading)

    summary = ""

    in_thesis = False

    for line in memo_markdown.split("\n"):

        if "## Thesis" in line:

            in_thesis = True

            continue

        if in_thesis and line.strip():

            summary = line.strip()

            break



    # Build citation mapping

    citations = []

    for i, item in enumerate(input_data.evidence_items, 1):

        citations.append({

            "citation_order": i,

            "evidence_id": item.get("id", ""),

            "document_id": item.get("document_id", ""),

            "company_id": item.get("company_id", ""),

            "role": item.get("role", "neutral"),

            "claim": item.get("claim", ""),

        })



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return MemoSynthesizerOutput(

        title=title,

        summary=summary,

        content_markdown=memo_markdown,

        content_json={"sections": memo_markdown.split("\n## ")},

        citations=citations,

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


