# MediTrack API

FastAPI backend for MediTrack.

## Develop

Start the database (from the repo root), then run the API:

```bash
docker compose up -d db
uv sync --extra dev
uv run fastapi dev src/mediatrack_api/main.py
```

Health check: <http://127.0.0.1:8000/health>
