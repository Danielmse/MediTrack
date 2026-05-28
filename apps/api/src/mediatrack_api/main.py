from fastapi import FastAPI

from .config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "service": settings.app_name}
