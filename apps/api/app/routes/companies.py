"""Company endpoints — CRUD and peer benchmarking."""



from typing import Any



from fastapi import APIRouter, Depends, Query

from pydantic import BaseModel, Field

from sqlalchemy import func, select

from sqlalchemy.ext.asyncio import AsyncSession



from apps.worker.worker.agents.peer_benchmark import PeerBenchmarkInput, run_peer_benchmark

from packages.db.strata_db.models.companies import Company

from packages.db.strata_db.models.documents import Document

from packages.db.strata_db.session import get_db_session



router = APIRouter(prefix="/companies", tags=["companies"])





@router.get("")

async def list_companies(

    sector: str | None = None,

    search: str | None = None,

    limit: int = Query(default=50, le=500),

    offset: int = Query(default=0, ge=0),

    db: AsyncSession = Depends(get_db_session),

):

    """List companies with optional filtering."""

    query = select(Company).where(Company.is_active.is_(True))



    if sector:

        query = query.where(Company.sector == sector)

    if search:

        query = query.where(

            Company.ticker.ilike(f"%{search}%") | Company.name.ilike(f"%{search}%")

        )



    # Get total count

    count_query = select(func.count()).select_from(query.subquery())

    total = (await db.execute(count_query)).scalar() or 0



    # Get paginated results

    query = query.order_by(Company.ticker).offset(offset).limit(limit)

    result = await db.execute(query)

    companies = result.scalars().all()



    return {

        "companies": [

            {

                "id": str(c.id),

                "ticker": c.ticker,

                "name": c.name,

                "sector": c.sector,

                "industry": c.industry,

                "country": c.country,

                "primary_exchange": c.primary_exchange,

            }

            for c in companies

        ],

        "total": total,

    }





@router.get("/{company_id}")

async def get_company(

    company_id: str,

    db: AsyncSession = Depends(get_db_session),

):

    """Get a single company with summary data."""

    from uuid import UUID



    result = await db.execute(select(Company).where(Company.id == UUID(company_id)))

    company = result.scalar_one_or_none()

    if not company:

        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Company not found")



    # Get document count

    doc_count = (await db.execute(

        select(func.count()).where(Document.company_id == company.id)

    )).scalar() or 0



    return {

        "id": str(company.id),

        "ticker": company.ticker,

        "name": company.name,

        "sector": company.sector,

        "industry": company.industry,

        "country": company.country,

        "primary_exchange": company.primary_exchange,

        "cik": company.cik,

        "document_count": doc_count,

    }





class PeerBenchmarkRequest(BaseModel):

    """Request body for peer benchmarking."""



    peer_company_ids: list[str]

    metrics: list[str] = Field(default_factory=lambda: ["revenue growth", "operating margins"])

    thesis_run_id: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    section_labels: list[str] = Field(default_factory=lambda: ["mda", "risk_factors", "business"])





@router.post("/{company_id}/benchmark")

async def benchmark_company(company_id: str, request: PeerBenchmarkRequest):

    """Run peer benchmark comparing target company against peers.



    Retrieves relevant disclosure sections and uses LLM to produce

    structured comparisons across specified metrics.

    """

    benchmark_output = await run_peer_benchmark(

        PeerBenchmarkInput(

            target_company_id=company_id,

            peer_company_ids=request.peer_company_ids,

            metrics=request.metrics,

            thesis_run_id=request.thesis_run_id,

            thesis_schema=request.thesis_schema,

            section_labels=request.section_labels,

        )

    )



    return {

        "target_company_id": benchmark_output.target_company_id,

        "peer_company_ids": benchmark_output.peer_company_ids,

        "overall_position": benchmark_output.overall_position,

        "key_advantages": benchmark_output.key_advantages,

        "key_risks": benchmark_output.key_risks,

        "comparisons": [c.model_dump() for c in benchmark_output.comparisons],

        "model_name": benchmark_output.model_name,

        "latency_ms": benchmark_output.latency_ms,

    }


