"""Workflow endpoints — status, events, agent run details."""



from fastapi import APIRouter



router = APIRouter(prefix="/workflows", tags=["workflows"])





@router.get("/{workflow_id}")

async def get_workflow_status(workflow_id: str):

    """Get workflow run status and agent step details."""

    return {"workflow_id": workflow_id, "status": "unknown"}





@router.get("/{workflow_id}/events")

async def get_workflow_events(workflow_id: str):

    """SSE stream of workflow progress events (placeholder)."""

    return {"workflow_id": workflow_id, "events": []}


