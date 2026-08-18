from fastapi import APIRouter

from ..services.pipeline_service import active_processor_name

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok", "pipeline": active_processor_name()}
