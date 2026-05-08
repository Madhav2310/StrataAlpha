"""Thesis endpoints — create, update, list, run workflows."""



import uuid



from fastapi import APIRouter, Depends

from pydantic import BaseModel, Field

from sqlalchemy.ext.asyncio import AsyncSession



from packages.db.strata_db.session import get_db_session

from apps.worker.worker.orchestration.thesis_workflow import run_thesis_workflow



router = APIRouter(prefix="/theses", tags=["theses"])





class ThesisCreateRequest(BaseModel):

    """Request body to create and optionally run a thesis."""



    text: str = ""  # Frontend sends 'text'

    raw_text: str = ""  # Also accept raw_text for backward compat

    title: str = ""

    horizon: str | None = None

    universe_filter: dict = Field(default_factory=dict)

    company_tickers: list[str] = Field(default_factory=list)

    company_ids: list[str] = Field(default_factory=list)  # Frontend sends this

    auto_run: bool = True





class ThesisRunRequest(BaseModel):

    """Request body to trigger a thesis workflow run."""



    company_ids: list[str] = Field(default_factory=list)

    portfolio_id: str | None = None





@router.get("")

async def list_theses():

    """List user's theses."""

    return {"theses": [], "total": 0}





@router.post("")

async def create_thesis(

    request: ThesisCreateRequest,

    db: AsyncSession = Depends(get_db_session),

):

    """Create a new thesis and optionally run the analysis workflow."""

    thesis_id = str(uuid.uuid4())



    # Support both 'text' and 'raw_text' field names

    thesis_text = request.text or request.raw_text

    companies = request.company_ids or request.company_tickers



    response: dict = {

        "thesis_id": thesis_id,

        "title": request.title,

        "status": "created",

    }



    if request.auto_run and thesis_text:

        result = await run_thesis_workflow(

            thesis_id=thesis_id,

            raw_text=thesis_text,

            title=request.title,

            horizon=request.horizon,

            universe_filter=request.universe_filter or None,

            company_ids=companies if companies else None,

            db_session=db,

        )



        response["status"] = result.status

        response["workflow_id"] = result.workflow_id

        response["thesis_schema"] = result.thesis_schema

        response["evidence_items"] = result.evidence_items

        response["memo_title"] = result.memo_title

        response["memo_markdown"] = result.memo_markdown

        response["critique"] = result.critique

        response["peer_benchmark"] = result.peer_benchmark

        response["steps"] = result.steps



    return response





@router.get("/{thesis_id}")

async def get_thesis(thesis_id: str):

    """Get thesis detail including parsed schema and runs."""

    return {"thesis_id": thesis_id}





@router.post("/{thesis_id}/run")

async def run_thesis(thesis_id: str, request: ThesisRunRequest | None = None):

    """Trigger a full thesis workflow run on an existing thesis."""

    return {"thesis_id": thesis_id, "status": "queued", "message": "Use POST /theses with auto_run=true for immediate execution"}


