"""Health and readiness endpoints."""



from fastapi import APIRouter



router = APIRouter(tags=["health"])





@router.get("/health")

async def health_check():

    """Basic liveness probe."""

    return {"status": "ok", "service": "strataalpha"}





@router.get("/ready")

async def readiness_check():

    """Readiness probe — can check DB connectivity later."""

    return {"status": "ready"}


