# Copyright 2026 Daniel Maturana — see LICENSE for terms.
from fastapi import FastAPI

from .catalog.medications import router as medications_router
from .catalog.packages import router as packages_router
from .config import settings
from .ordering.router import router as ordering_router

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(medications_router, prefix=settings.api_v1_prefix)
app.include_router(packages_router, prefix=settings.api_v1_prefix)
app.include_router(ordering_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "service": settings.app_name}
