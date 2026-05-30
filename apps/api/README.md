# MediTrack API

FastAPI + PostgreSQL backend for MediTrack. Async SQLAlchemy 2.0, Alembic
migrations, and the Swedish NPL medication register exposed over REST.

## Develop

From the repo root, start PostgreSQL (18 + pgvector):

```bash
docker compose up -d db
```

Then, from `apps/api/`:

```bash
uv sync --extra dev
uv run alembic upgrade head        # enables pgvector + creates the schema
uv run fastapi dev src/mediatrack_api/main.py
```

- Health: <http://127.0.0.1:8000/health>
- Interactive API docs (OpenAPI): <http://127.0.0.1:8000/docs>

## Load the medication register

The register is populated from the NPL open dataset (see
[`../../notebooks/README.md`](../../notebooks/README.md) for how to obtain it —
the raw data is not committed):

```bash
uv run python -m mediatrack_api.ingest ../../raw_data/npl
```

This parses ~43.5k product files and upserts one `Medication` per `nplid` plus
its orderable `Package` rows (~198k), decoding the form and route lexicons to
Swedish terms. It is idempotent — re-running refreshes the data without
creating duplicates.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/medications` | List/search — filter by `q` (name substring) and `atc` (prefix); `limit`/`offset` paging |
| `GET` | `/api/v1/medications/{nplid}` | Fetch a single medication, or `404` |

## Checks

```bash
uv run ruff check . && uv run ruff format --check .
uv run pyright src tests
uv run pytest                       # uses a throwaway Postgres test database
```
