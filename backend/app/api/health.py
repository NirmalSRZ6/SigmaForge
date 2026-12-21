from fastapi import APIRouter, Request, Response

from app.database.sqlite import connected
from app.models.health import Health

router = APIRouter(prefix="/api/v1")


@router.get("/health", responses={503: {"model": Health}})
def health(request: Request, response: Response) -> Health:
    available = connected(request.app.state.database)
    if not available:
        response.status_code = 503
    return Health(
        status="healthy" if available else "degraded",
        backend="connected",
        database="connected" if available else "unavailable",
        version=request.app.version,
    )
