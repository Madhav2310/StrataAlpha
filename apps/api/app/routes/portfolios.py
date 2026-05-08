"""Portfolio endpoints — upload, CRUD, diagnostics."""



from typing import Any



from fastapi import APIRouter

from pydantic import BaseModel, Field



from apps.worker.worker.agents.portfolio_diagnostics import (

    Holding,

    PortfolioDiagnosticsInput,

    run_portfolio_diagnostics,

)



router = APIRouter(prefix="/portfolios", tags=["portfolios"])





@router.get("")

async def list_portfolios():

    """List user's portfolios."""

    return {"portfolios": [], "total": 0}





@router.post("")

async def create_portfolio():

    """Create portfolio from uploaded file or manual entry."""

    return {"message": "not implemented yet"}





@router.get("/{portfolio_id}")

async def get_portfolio(portfolio_id: str):

    """Get portfolio with positions and diagnostics summary."""

    return {"portfolio_id": portfolio_id}





class DiagnosticsRequest(BaseModel):

    """Request body for portfolio diagnostics."""



    holdings: list[Holding] = Field(default_factory=list)

    thesis_run_id: str = ""

    thesis_text: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    evidence_items: list[dict[str, Any]] = Field(default_factory=list)

    benchmark_refs: list[str] = Field(default_factory=list)

    constraints: dict[str, Any] = Field(default_factory=dict)





@router.post("/{portfolio_id}/diagnostics")

async def run_diagnostics(portfolio_id: str, request: DiagnosticsRequest):

    """Run portfolio diagnostics agent.



    Computes exposures, concentration, thesis alignment,

    and suggests rebalance candidates.

    """

    output = await run_portfolio_diagnostics(

        PortfolioDiagnosticsInput(

            portfolio_id=portfolio_id,

            holdings=request.holdings,

            thesis_run_id=request.thesis_run_id,

            thesis_text=request.thesis_text,

            thesis_schema=request.thesis_schema,

            evidence_items=request.evidence_items,

            benchmark_refs=request.benchmark_refs,

            constraints=request.constraints,

        )

    )



    return {

        "portfolio_id": output.portfolio_id,

        "exposures": output.exposures,

        "concentration": output.concentration.model_dump(),

        "thesis_alignment": output.thesis_alignment.model_dump(),

        "rebalance_candidates": [c.model_dump() for c in output.rebalance_candidates],

        "summary": output.summary,

        "model_name": output.model_name,

        "latency_ms": output.latency_ms,

    }


