"""Thesis Decomposer Agent.



Takes natural-language investment thesis text and produces a structured schema:

- entities (companies, sectors, geographies)

- kpi_conditions (metrics + trend/threshold)

- risk_flags

- screening_hints

- benchmark_preferences

- time_horizon



Uses frontier model with forced JSON output.

"""



import json

import uuid

from datetime import datetime, timezone

from typing import Any



from pydantic import BaseModel, Field



from packages.clients.strata_clients.llm_gateway import ModelTier, get_chat_model



SYSTEM_PROMPT = """You are an expert equity research analyst AI. Your job is to decompose a natural-language investment thesis into a structured, machine-usable schema.



Given a thesis (which may be a few sentences or a few paragraphs), extract:



1. **thesis_type**: One of: "long", "short", "relative_value", "event_driven", "thematic", "contrarian"

2. **entities**: Companies, sectors, industries, geographies, or segments mentioned or implied.

3. **kpi_conditions**: Specific financial metrics and the conditions that define the thesis (e.g., "net_retention decelerating", "revenue_growth > 20%", "SBC_pct_revenue > 25%"). Each should have:

   - name: the metric name (snake_case)

   - operator: one of "gt", "lt", "gte", "lte", "eq", "trending_up", "trending_down", "decelerating", "accelerating", "stable"

   - target: numeric target if applicable (null if trend-based)

   - trend: directional description

4. **risk_flags**: Risks the thesis implies (e.g., "balance_sheet_leverage", "regulatory_overhang", "customer_concentration", "sbc_dilution")

5. **screening_hints**: Criteria for finding matching companies if the thesis is about a category, not a specific name (e.g., "mid-cap US SaaS", "EV/Sales 5-10x")

6. **benchmark_preferences**: Relevant benchmarks or indices (e.g., "SPY", "QQQ", "IGV", "XLK")

7. **time_horizon**: "short_term" (< 3 months), "medium_term" (3-12 months), "long_term" (> 1 year)



Return ONLY valid JSON matching this schema. No explanation, no markdown fences."""



OUTPUT_SCHEMA = {

    "type": "object",

    "required": ["thesis_type", "entities", "kpi_conditions", "risk_flags", "time_horizon"],

    "properties": {

        "thesis_type": {"type": "string"},

        "entities": {"type": "array", "items": {"type": "string"}},

        "kpi_conditions": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "name": {"type": "string"},

                    "operator": {"type": "string"},

                    "target": {},

                    "trend": {"type": "string"},

                },

            },

        },

        "risk_flags": {"type": "array", "items": {"type": "string"}},

        "screening_hints": {"type": "array", "items": {"type": "string"}},

        "benchmark_preferences": {"type": "array", "items": {"type": "string"}},

        "time_horizon": {"type": "string"},

    },

}





class KpiCondition(BaseModel):

    name: str

    operator: str

    target: float | str | None = None

    trend: str = ""





class ThesisDecomposition(BaseModel):

    """Structured output from the Thesis Decomposer."""



    thesis_type: str

    entities: list[str] = Field(default_factory=list)

    kpi_conditions: list[KpiCondition] = Field(default_factory=list)

    risk_flags: list[str] = Field(default_factory=list)

    screening_hints: list[str] = Field(default_factory=list)

    benchmark_preferences: list[str] = Field(default_factory=list)

    time_horizon: str = "medium_term"





class ThesisDecomposerInput(BaseModel):

    """Input contract for the Thesis Decomposer agent."""



    thesis_id: str

    raw_text: str

    horizon: str | None = None

    universe_filter: dict[str, Any] = Field(default_factory=dict)





class ThesisDecomposerOutput(BaseModel):

    """Output contract for the Thesis Decomposer agent."""



    schema_version: str = "1.0"

    parsed: ThesisDecomposition

    model_name: str = ""

    latency_ms: int = 0





async def run_thesis_decomposer(input_data: ThesisDecomposerInput) -> ThesisDecomposerOutput:

    """Execute the thesis decomposer agent.



    Args:

        input_data: Thesis ID and raw natural-language text.



    Returns:

        Structured thesis decomposition with typed fields.

    """

    start = datetime.now(timezone.utc)



    llm = get_chat_model(tier=ModelTier.frontier, temperature=0.0)



    user_message = f"""Investment Thesis:

---

{input_data.raw_text}

---



{"Time horizon hint: " + input_data.horizon if input_data.horizon else ""}

{"Universe filter: " + json.dumps(input_data.universe_filter) if input_data.universe_filter else ""}



Decompose this thesis into the structured JSON schema."""



    messages = [

        {"role": "system", "content": SYSTEM_PROMPT},

        {"role": "user", "content": user_message},

    ]



    response = await llm.ainvoke(messages)

    raw_output = response.content



    # Parse JSON from response (handle potential markdown fences)

    json_str = raw_output.strip()

    if json_str.startswith("```"):

        json_str = json_str.split("\n", 1)[1]

        json_str = json_str.rsplit("```", 1)[0]



    parsed_data = json.loads(json_str)

    decomposition = ThesisDecomposition(**parsed_data)



    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)



    return ThesisDecomposerOutput(

        schema_version="1.0",

        parsed=decomposition,

        model_name=llm.model_name,

        latency_ms=elapsed_ms,

    )


