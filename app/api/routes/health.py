from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health():
    """
    Liveness probe.

    Deliberately touches nothing: no Gemini call, no database query. It is used
    as a keep-alive ping to stop the host from spinning the container down, so
    it has to stay cheap enough to run every few minutes.
    """
    return {"status": "ok"}