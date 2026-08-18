"""Orchestrates a job: normalize -> extract -> reconcile.

Extraction runs on a thread pool so the upload endpoint returns a job_id
immediately and the client polls for status. The mock finishes in
milliseconds; Gemini takes a few seconds, which is exactly why the async
shape earns its keep.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from ..pipeline import get_processor
from ..pipeline.base import PipelineError
from ..pipeline.preprocess import normalize
from ..pipeline.reconciliation import reconcile
from .job_store import JobStatus, store

log = logging.getLogger("mto.service")

_executor = ThreadPoolExecutor(max_workers=4)
# Processor is chosen once at startup; it holds the model client.
_processor = get_processor()


def active_processor_name() -> str:
    return _processor.name


def submit(job_id: str, data: bytes, declared_mime: str) -> None:
    """Queue a job for background processing."""
    store.update(job_id, status=JobStatus.PROCESSING)
    _executor.submit(_run, job_id, data, declared_mime)


def _run(job_id: str, data: bytes, declared_mime: str) -> None:
    try:
        png, mime, warnings = normalize(data, declared_mime)
        # Keep the render so the frontend can preview exactly what we fed the
        # pipeline, PDFs included.
        store.update(job_id, image=png)
        result = _processor.extract(png, mime, job_id)
        result = reconcile(result)
        result.warnings.extend(warnings)
        store.update(job_id, status=JobStatus.DONE, result=result)
    except ValueError as exc:
        # normalization failure -> unreadable drawing
        store.update(job_id, status=JobStatus.ERROR, error=f"Unreadable drawing: {exc}")
    except PipelineError as exc:
        store.update(job_id, status=JobStatus.ERROR, error=str(exc))
    except Exception as exc:  # last-resort guard so a job never hangs in PROCESSING
        log.exception("Unexpected pipeline failure for job %s", job_id)
        store.update(job_id, status=JobStatus.ERROR, error=f"Internal error: {exc}")


def run_sync(data: bytes, declared_mime: str, name: str):
    """Synchronous variant used by POST /api/extract and by tests."""
    png, mime, warnings = normalize(data, declared_mime)
    result = reconcile(_processor.extract(png, mime, name))
    result.warnings.extend(warnings)
    return result
