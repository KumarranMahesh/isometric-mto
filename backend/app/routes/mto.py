"""MTO endpoints.

Async contract:
    POST /api/upload            -> {job_id}
    GET  /api/mto/{job_id}       -> {status, mto?}
    GET  /api/mto/{job_id}/csv   -> CSV download
    GET  /api/mto/{job_id}/image -> normalized PNG render (for the preview)
Plus a synchronous convenience:
    POST /api/extract            -> the MTO directly (handy for scripts/tests)
"""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from ..config import get_settings
from ..models import MTOResult
from ..services import pipeline_service
from ..services.file_service import FileValidationError, validate_upload
from ..services.job_store import JobStatus, store
from ..utils.csv_export import mto_to_csv

router = APIRouter(prefix="/api", tags=["mto"])


class UploadResponse(BaseModel):
    job_id: str
    filename: str


class StatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    filename: str
    mto: MTOResult | None = None
    error: str | None = None


async def _read_validated(file: UploadFile) -> bytes:
    settings = get_settings()
    data = await file.read()
    try:
        validate_upload(data, file.content_type or "", settings.max_upload_bytes)
    except FileValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return data


@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    data = await _read_validated(file)
    job = store.create(file.filename or "drawing")
    pipeline_service.submit(job.id, data, file.content_type or "")
    return UploadResponse(job_id=job.id, filename=job.filename)


@router.get("/mto/{job_id}", response_model=StatusResponse)
def get_mto(job_id: str) -> StatusResponse:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job id.")
    return StatusResponse(
        job_id=job.id, status=job.status, filename=job.filename,
        mto=job.result, error=job.error,
    )


@router.get("/mto/{job_id}/csv")
def get_csv(job_id: str) -> Response:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job id.")
    if job.status != JobStatus.DONE or job.result is None:
        raise HTTPException(status_code=409, detail="MTO is not ready yet.")
    csv_bytes = mto_to_csv(job.result)
    filename = f"mto_{job_id}.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/mto/{job_id}/image")
def get_image(job_id: str) -> Response:
    """Return the normalized PNG so the frontend can preview any input, PDFs
    included. Available as soon as preprocessing has run."""
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown job id.")
    if job.image is None:
        raise HTTPException(status_code=409, detail="Drawing render is not ready yet.")
    return Response(content=job.image, media_type="image/png")


@router.post("/extract", response_model=MTOResult)
async def extract(file: UploadFile = File(...)) -> MTOResult:
    """Synchronous one-shot extraction."""
    data = await _read_validated(file)
    try:
        return pipeline_service.run_sync(data, file.content_type or "", file.filename or "drawing")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Unreadable drawing: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Extraction failed: {exc}")
