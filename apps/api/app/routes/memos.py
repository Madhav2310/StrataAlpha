"""Memo endpoints — CRUD, versioning, sharing, critique."""



from typing import Any



from fastapi import APIRouter

from pydantic import BaseModel, Field



from apps.worker.worker.agents.critique import CritiqueInput, run_critique



router = APIRouter(prefix="/memos", tags=["memos"])





@router.get("")

async def list_memos():

    """List memos for user/organization."""

    return {"memos": [], "total": 0}





@router.get("/{memo_id}")

async def get_memo(memo_id: str):

    """Get memo with citations, sections, and critique notes."""

    return {"memo_id": memo_id}





class CritiqueRequest(BaseModel):

    """Request body for memo critique."""



    memo_markdown: str

    thesis_text: str = ""

    thesis_schema: dict[str, Any] = Field(default_factory=dict)

    evidence_items: list[dict[str, Any]] = Field(default_factory=list)

    critique_mode: str = "full"





@router.post("/{memo_id}/critique")

async def critique_memo(memo_id: str, request: CritiqueRequest):

    """Run the critique agent on a memo.



    Validates claims, checks citation coverage, identifies contradictions,

    and flags sections with insufficient evidence support.

    """

    critique_output = await run_critique(

        CritiqueInput(

            memo_id=memo_id,

            memo_markdown=request.memo_markdown,

            thesis_text=request.thesis_text,

            thesis_schema=request.thesis_schema,

            evidence_items=request.evidence_items,

            critique_mode=request.critique_mode,

        )

    )



    return {

        "memo_id": memo_id,

        "overall_confidence": critique_output.overall_confidence,

        "verdict": critique_output.verdict,

        "has_blocking_issues": critique_output.has_blocking_issues,

        "issues": [i.model_dump() for i in critique_output.issues],

        "section_scores": {k: v.model_dump() for k, v in critique_output.section_scores.items()},

        "summary": critique_output.summary,

        "model_name": critique_output.model_name,

        "latency_ms": critique_output.latency_ms,

    }


