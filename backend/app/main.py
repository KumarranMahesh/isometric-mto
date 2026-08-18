"""FastAPI entrypoint.

Wires CORS for the Next.js dev server, mounts the routers, and installs a
couple of exception handlers so every failure leaves as structured JSON the
frontend can render, never a bare stack trace.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .routes import health, mto
from .services.pipeline_service import active_processor_name

logging.basicConfig(level=logging.INFO)

settings = get_settings()

app = FastAPI(
    title="Isometric to MTO",
    version="1.0.0",
    description="Upload a piping isometric; get a structured Material Take-Off.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(mto.router)


@app.exception_handler(RequestValidationError)
async def _validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid request.", "errors": exc.errors()})


@app.get("/")
def root() -> dict:
    return {
        "service": "isometric-to-mto",
        "pipeline": active_processor_name(),
        "docs": "/docs",
    }
