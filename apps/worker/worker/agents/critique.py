"""Critique Agent — validates memo claims and flags unsupported assertions.



Acts as a "Devil's Advocate" for investment memos:

1. Check every factual claim has a supporting citation

2. Search for contradicting evidence (disconfirmation)

3. Flag sections with low evidence density or high speculation

4. Rate overall confidence and suggest revisions



Uses frontier-tier model for nuanced judgment.

"""



import json

import logging

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model



logger = logging.getLogger(__name__)



SYSTEM_PROMPT = """You are a senior research reviewer and risk analyst. Your job is to rigorously critique investment memos by identifying:



1. UNSUPPORTED CLAIMS: Factual assertions that lack citation or evidence

2. CONTRADICTIONS: Where the memo's claims conflict with each other or with cited evidence

3. SPECULATION FLAGS: Sections where the memo speculates beyond what evidence supports

4. MISSING PERSPECTIVES: Important counter-arguments or risks not addressed

5. EVIDENCE GAPS: Key areas where more evidence is needed



You are thorough, skeptical, and constructive. You do NOT simply agree with the memo.



Output format — JSON:

{

  "overall_confidence": 0.0-1.0,

  "verdict": "strong" | "moderate" | "weak" | "insufficient",

  "issues": [

    {

      "type": "unsupported_claim" | "contradiction" | "speculation" | "missing_perspective" | "evidence_gap",

      "severity": "blocking" | "major" | "minor",

      "location": "section name or quote from memo",

      "description": "what the issue is",

      "suggestion": "how to fix it"

    }

  ],

  "section_scores": {

    "key_positives": {"evidence_density": 0.0-1.0, "notes": "..."},

    "key_negatives": {"evidence_density": 0.0-1.0, "notes": "..."},

    "portfolio_impact": {"evidence_density": 0.0-1.0, "notes": "..."},

    "actions": {"evidence_density": 0.0-1.0, "notes": "..."}

  },

  "summary": "2-3 sentence overall assessment"

}



RULES:

- Be specific: quote the problematic text when flagging issues

- A claim is "unsupported" if it makes a factual assertion (number, trend, comparison) without a citation marker

- "Blocking" severity means the memo should not be published without addressing it

- If evidence is thin overall, say so clearly — don't give false confidence

- Consider whether the actions (buy/sell/watch) are justified by the evidence presented

"""





class CritiqueInput(BaseModel):

    """Input contract for the Critique Agent."""



    memo_id: str

    memo_markdown: str

    thesis_text: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    evidence_items: list[dict[str, Any]] = Field(default_factory=list)

    critique_mode: str = "full"  # support_check, contradiction_check, compliance_check, full





class CritiqueIssue(BaseModel):

    """A single issue found during critique."""



    type: str  # unsupported_claim, contradiction, speculation, missing_perspective, evidence_gap

    severity: str  # blocking, major, minor

    location: str

    description: str

    suggestion: str = ""





class SectionScore(BaseModel):

    """Evidence density score for a memo section."""



    evidence_density: float = 0.0

    notes: str = ""





class CritiqueOutput(BaseModel):

    """Output contract for the Critique Agent."""



    overall_confidence: float = 0.0

    verdict: str = "insufficient"  # strong, moderate, weak, insufficient

    issues: list[CritiqueIssue] = Field(default_factory=list)

    section_scores: dict[str, SectionScore] = Field(default_factory=dict)

    summary: str = ""

    has_blocking_issues: bool = False

    model_name: str = ""

    latency_ms: int = 0





def _build_critique_prompt(input_data: CritiqueInput) -> str:

    """Build the critique prompt based on mode."""

    mode_instructions = {

        "support_check": "Focus ONLY on whether each claim is properly supported by cited evidence.",

        "contradiction_check": "Focus ONLY on finding internal contradictions and conflicts with evidence.",

        "compliance_check": "Focus ONLY on whether the memo follows the required structure and citation rules.",

        "full": "Perform a complete critique covering all issue types.",

    }



    instruction = mode_instructions.get(input_data.critique_mode, mode_instructions["full"])



    # Build evidence summary

    evidence_summary = ""

    if input_data.evidence_items:

        evidence_lines = []

        for i, item in enumerate(input_data.evidence_items, 1):

            role = item.get("role", "neutral")

            claim = item.get("claim", "")

            evidence_lines.append(f"[{i}] ({role}) {claim}")

        evidence_summary = "\n".join(evidence_lines)

    else:

        evidence_summary = "No evidence items provided."



    return f"""Critique the following investment memo.



MODE: {input_data.critique_mode}

INSTRUCTION: {instruction}



ORIGINAL THESIS:

{input_data.thesis_text}



MEMO TO CRITIQUE:

---

{input_data.memo_markdown}

---



AVAILABLE EVIDENCE ({len(input_data.evidence_items)} items):

{evidence_summary}



Perform your critique now. Return JSON only."""





async def run_critique(input_data: CritiqueInput) -> CritiqueOutput:

    """Execute the critique agent on a memo.



    Validates claims, checks citation coverage, identifies contradictions,

    and flags sections with insufficient evidence support.



    Args:

        input_data: Memo content, thesis context, and evidence for validation.



    Returns:

        Critique output with issues, confidence scores, and revision suggestions.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.frontier, temperature=0.0)



    user_content = _build_critique_prompt(input_data)



    messages = [

        {"role": "system", "content": SYSTEM_PROMPT},

        {"role": "user", "content": user_content},

    ]



    response = await llm.ainvoke(messages)

    raw = response.content.strip()



    # Parse JSON response

    if raw.startswith("```"):

        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]



    try:

        critique_data = json.loads(raw)

    except json.JSONDecodeError:

        logger.warning("Failed to parse critique response as JSON, returning minimal output")

        elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

        return CritiqueOutput(

            overall_confidence=0.0,

            verdict="insufficient",

            summary="Critique agent failed to produce structured output.",

            model_name=llm.model_name,

            latency_ms=elapsed_ms,

        )



    # Build issues list

    issues: list[CritiqueIssue] = []

    for issue_data in critique_data.get("issues", []):

        issues.append(CritiqueIssue(

            type=issue_data.get("type", "evidence_gap"),

            severity=issue_data.get("severity", "minor"),

            location=issue_data.get("location", ""),

            description=issue_data.get("description", ""),

            suggestion=issue_data.get("suggestion", ""),

        ))



    # Build section scores

    section_scores: dict[str, SectionScore] = {}

    for section_name, score_data in critique_data.get("section_scores", {}).items():

        if isinstance(score_data, dict):

            section_scores[section_name] = SectionScore(

                evidence_density=score_data.get("evidence_density", 0.0),

                notes=score_data.get("notes", ""),

            )



    has_blocking = any(i.severity == "blocking" for i in issues)



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return CritiqueOutput(

        overall_confidence=critique_data.get("overall_confidence", 0.0),

        verdict=critique_data.get("verdict", "insufficient"),

        issues=issues,

        section_scores=section_scores,

        summary=critique_data.get("summary", ""),

        has_blocking_issues=has_blocking,

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


