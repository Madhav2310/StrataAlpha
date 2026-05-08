"""Portfolio Diagnostics Agent — exposures, concentration, thesis fit, rebalance candidates.



Makes the system portfolio-aware:

1. Compute sector/industry/factor exposures

2. Analyze concentration (top holdings, sectors, themes)

3. Score each holding's alignment to the active thesis

4. Suggest candidate adjustments (off-thesis holdings, replacements)

"""



import json

import logging

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model



logger = logging.getLogger(__name__)



DIAGNOSTICS_PROMPT = """You are a portfolio analyst. Given a portfolio's holdings and an investment thesis, analyze the portfolio and produce a diagnostics report.



PORTFOLIO HOLDINGS:

{holdings_text}



THESIS CONTEXT:

{thesis_text}



EVIDENCE CONTEXT (from thesis analysis):

{evidence_text}



Analyze and return JSON:

{{

  "exposures": {{

    "sectors": {{"sector_name": weight_pct}},

    "top_holdings": [{{"company_id": "...", "weight_pct": N, "thesis_alignment": "aligned"|"neutral"|"off_thesis"}}]

  }},

  "concentration": {{

    "top5_weight_pct": N,

    "top10_weight_pct": N,

    "hhi_score": N,

    "flags": ["concentration warnings"]

  }},

  "thesis_alignment": {{

    "aligned_weight_pct": N,

    "neutral_weight_pct": N,

    "off_thesis_weight_pct": N,

    "off_thesis_holdings": [{{"company_id": "...", "weight_pct": N, "reason": "why off-thesis"}}]

  }},

  "rebalance_candidates": [

    {{

      "action": "trim"|"exit"|"add"|"increase",

      "company_id": "...",

      "rationale": "why",

      "urgency": "high"|"medium"|"low"

    }}

  ],

  "summary": "2-3 sentence portfolio assessment"

}}



RULES:

- Use actual numbers from holdings data

- Be specific about which holdings are off-thesis and why

- Rebalance suggestions should be practical and constrained

- If data is insufficient, say so rather than guessing"""





class Holding(BaseModel):

    """A single portfolio holding."""



    company_id: str

    ticker: str = ""

    company_name: str = ""

    weight_pct: float = 0.0

    sector: str = ""

    shares: float = 0.0

    market_value: float = 0.0





class PortfolioDiagnosticsInput(BaseModel):

    """Input contract for the Portfolio Diagnostics Agent."""



    portfolio_id: str

    holdings: list[Holding] = Field(default_factory=list)

    thesis_run_id: str = ""

    thesis_text: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    evidence_items: list[dict[str, Any]] = Field(default_factory=list)

    benchmark_refs: list[str] = Field(default_factory=list)

    constraints: dict[str, Any] = Field(default_factory=dict)





class ConcentrationMetrics(BaseModel):

    """Concentration analysis output."""



    top5_weight_pct: float = 0.0

    top10_weight_pct: float = 0.0

    hhi_score: float = 0.0

    flags: list[str] = Field(default_factory=list)





class ThesisAlignment(BaseModel):

    """Thesis alignment analysis output."""



    aligned_weight_pct: float = 0.0

    neutral_weight_pct: float = 0.0

    off_thesis_weight_pct: float = 0.0

    off_thesis_holdings: list[dict[str, Any]] = Field(default_factory=list)





class RebalanceCandidate(BaseModel):

    """A suggested portfolio adjustment."""



    action: str  # trim, exit, add, increase

    company_id: str

    rationale: str = ""

    urgency: str = "medium"  # high, medium, low





class PortfolioDiagnosticsOutput(BaseModel):

    """Output contract for the Portfolio Diagnostics Agent."""



    portfolio_id: str

    exposures: dict[str, Any] = Field(default_factory=dict)

    concentration: ConcentrationMetrics = Field(default_factory=ConcentrationMetrics)

    thesis_alignment: ThesisAlignment = Field(default_factory=ThesisAlignment)

    rebalance_candidates: list[RebalanceCandidate] = Field(default_factory=list)

    summary: str = ""

    model_name: str = ""

    latency_ms: int = 0





def _compute_basic_metrics(holdings: list[Holding]) -> dict[str, Any]:

    """Compute basic concentration/exposure metrics from holdings data."""

    if not holdings:

        return {"sectors": {}, "top5_weight": 0, "top10_weight": 0, "hhi": 0}



    # Sort by weight

    sorted_holdings = sorted(holdings, key=lambda h: h.weight_pct, reverse=True)



    # Top N weights

    top5 = sum(h.weight_pct for h in sorted_holdings[:5])

    top10 = sum(h.weight_pct for h in sorted_holdings[:10])



    # HHI (Herfindahl-Hirschman Index) - sum of squared weights

    hhi = sum(h.weight_pct**2 for h in holdings)



    # Sector breakdown

    sectors: dict[str, float] = {}

    for h in holdings:

        sector = h.sector or "Unknown"

        sectors[sector] = sectors.get(sector, 0) + h.weight_pct



    return {

        "sectors": sectors,

        "top5_weight": round(top5, 2),

        "top10_weight": round(top10, 2),

        "hhi": round(hhi, 2),

    }





def _format_holdings_for_prompt(holdings: list[Holding]) -> str:

    """Format holdings into a readable text for the LLM."""

    if not holdings:

        return "No holdings data available."



    lines = []

    sorted_holdings = sorted(holdings, key=lambda h: h.weight_pct, reverse=True)

    for h in sorted_holdings[:30]:  # Cap at top 30 for prompt space

        ticker_str = f" ({h.ticker})" if h.ticker else ""

        sector_str = f" [{h.sector}]" if h.sector else ""

        lines.append(f"- {h.company_name or h.company_id}{ticker_str}{sector_str}: {h.weight_pct:.1f}%")



    return "\n".join(lines)





async def run_portfolio_diagnostics(

    input_data: PortfolioDiagnosticsInput,

) -> PortfolioDiagnosticsOutput:

    """Execute the portfolio diagnostics agent.



    Computes exposures, concentration, thesis alignment, and suggests

    rebalance candidates for the given portfolio and thesis context.



    Args:

        input_data: Portfolio holdings, thesis context, and constraints.



    Returns:

        Diagnostics report with exposures, alignment, and rebalance suggestions.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.frontier, temperature=0.0)



    # Compute basic metrics locally (no LLM needed)

    basic_metrics = _compute_basic_metrics(input_data.holdings)



    # Format for prompt

    holdings_text = _format_holdings_for_prompt(input_data.holdings)



    evidence_text = ""

    if input_data.evidence_items:

        evidence_lines = []

        for i, item in enumerate(input_data.evidence_items[:10], 1):

            role = item.get("role", "neutral")

            claim = item.get("claim", "")

            evidence_lines.append(f"[{i}] ({role}) {claim}")

        evidence_text = "\n".join(evidence_lines)

    else:

        evidence_text = "No evidence context available."



    thesis_text = input_data.thesis_text or json.dumps(input_data.thesis_schema, indent=2)



    prompt = DIAGNOSTICS_PROMPT.format(

        holdings_text=holdings_text,

        thesis_text=thesis_text,

        evidence_text=evidence_text,

    )



    messages = [{"role": "user", "content": prompt}]



    try:

        response = await llm.ainvoke(messages)

        raw = response.content.strip()



        if raw.startswith("```"):

            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]



        diagnostics_data = json.loads(raw)

    except (json.JSONDecodeError, Exception) as e:

        logger.warning(f"Failed to parse diagnostics response: {e}")

        elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)

        return PortfolioDiagnosticsOutput(

            portfolio_id=input_data.portfolio_id,

            exposures={"sectors": basic_metrics["sectors"]},

            concentration=ConcentrationMetrics(

                top5_weight_pct=basic_metrics["top5_weight"],

                top10_weight_pct=basic_metrics["top10_weight"],

                hhi_score=basic_metrics["hhi"],

            ),

            summary="Diagnostics agent failed to produce full analysis; basic metrics computed locally.",

            model_name=llm.model_name,

            latency_ms=elapsed_ms,

        )



    # Build structured output

    concentration_data = diagnostics_data.get("concentration", {})

    alignment_data = diagnostics_data.get("thesis_alignment", {})



    rebalance_candidates = []

    for candidate in diagnostics_data.get("rebalance_candidates", []):

        rebalance_candidates.append(RebalanceCandidate(

            action=candidate.get("action", "trim"),

            company_id=candidate.get("company_id", ""),

            rationale=candidate.get("rationale", ""),

            urgency=candidate.get("urgency", "medium"),

        ))



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return PortfolioDiagnosticsOutput(

        portfolio_id=input_data.portfolio_id,

        exposures=diagnostics_data.get("exposures", {"sectors": basic_metrics["sectors"]}),

        concentration=ConcentrationMetrics(

            top5_weight_pct=concentration_data.get("top5_weight_pct", basic_metrics["top5_weight"]),

            top10_weight_pct=concentration_data.get("top10_weight_pct", basic_metrics["top10_weight"]),

            hhi_score=concentration_data.get("hhi_score", basic_metrics["hhi"]),

            flags=concentration_data.get("flags", []),

        ),

        thesis_alignment=ThesisAlignment(

            aligned_weight_pct=alignment_data.get("aligned_weight_pct", 0),

            neutral_weight_pct=alignment_data.get("neutral_weight_pct", 0),

            off_thesis_weight_pct=alignment_data.get("off_thesis_weight_pct", 0),

            off_thesis_holdings=alignment_data.get("off_thesis_holdings", []),

        ),

        rebalance_candidates=rebalance_candidates,

        summary=diagnostics_data.get("summary", ""),

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


