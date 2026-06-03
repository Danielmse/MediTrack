# MediTrack API

FastAPI async backend for MediTrack. Python 3.12, uv, SQLAlchemy 2.0 (async),
Alembic, asyncpg, Pydantic v2. PostgreSQL 18 + pgvector.

## Develop

```bash
docker compose up -d db seaweedfs embeddings
cd apps/api
uv sync --extra dev
uv run alembic upgrade head
uv run fastapi dev src/mediatrack_api/main.py   # → http://127.0.0.1:8001/docs
```

## Load the data

### 1 — NPL medication register

Raw data not committed — see [`../../notebooks/README.md`](../../notebooks/README.md):

```bash
uv run python -m mediatrack_api.catalog.ingest ../../raw_data/npl
```

Parses ~43.5k product XML files; upserts `medications` + `packages` (~198k rows).
Decodes form and route lexicons to Swedish names. Idempotent.

### 2 — SmPC product documents

```bash
curl -sL "https://docetp.mpa.se/LMF/Reports/Lakemedelsfakta%20produktdokument-1.1.xml" \
  -o raw_data/documents/produktdokument.xml

python scripts/fetch_documents.py --types SmPC   # ~8k PDFs, ~0.8 GB, resumable

uv run python -m mediatrack_api.catalog.ingest_documents ../../raw_data/documents
```

Populates `documents` (8,018 rows) and `medication_documents` (13,142 links).
Blobs stored in SeaweedFS; extracted text stored in Postgres.

### 3 — Embeddings

```bash
docker compose up -d embeddings   # Qwen3-Embedding-0.6B via HF TEI on GPU
uv run python -m mediatrack_api.catalog.embed_medications
```

One 1024-dim vector per medication — identity + substance name + a 2000-char
indication-anchored excerpt from the linked SmPC. Stored in `medications.embedding`
with an HNSW cosine index. Powers `GET /medications/search`.

### 4 — Ordering layer (synthetic)

```bash
uv run python -m mediatrack_api.ordering.seed
```

No external data needed. Generates 282 wards, 12 suppliers, 63k price rows,
24k orders (2022–2024), 226k order lines, and 11k stock cards (~25% below par).
Distributions calibrated from CAPO California procurement data and USAID SCMS
shipment pricing.

## Endpoints

### Catalog

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/medications` | `q` name, `atc` prefix, `form`, `route`, `has_substance`, `has_docs`, `has_packages`; paged |
| `GET` | `/api/v1/medications/search` | Semantic search — builds eligible set via SQL filters first, then ranks by cosine similarity; same filter params as list endpoint |
| `GET` | `/api/v1/medications/{nplid}` | Single medication including `substance_name` |
| `GET` | `/api/v1/medications/{nplid}/packages` | `live=true` = orderable only |
| `GET` | `/api/v1/medications/{nplid}/details` | Substance + SmPC documents with extracted text |

### Ordering

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/wards` | `region`, `type` filters; paged |
| `GET` | `/api/v1/wards/{id}/stock` | Stock cards with `medication_name` and `pack_text` joined from catalog |
| `GET` | `/api/v1/wards/{id}/orders` | Newest first; `status` filter |
| `GET` | `/api/v1/wards/{id}/transactions` | Movement log; `nplpackid` filter |
| `GET` | `/api/v1/suppliers` | All distributors |
| `GET` | `/api/v1/orders` | `ward_id`, `supplier_id`, `status` filters; paged |
| `GET` | `/api/v1/orders/{id}` | Full order — line items include `medication_name` and `pack_text` |

### Analytics

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/dashboard` | KPIs: ward count, active packages, below-par items, open orders; pipeline by status; stock health by ward type; top below-par wards |
| `GET` | `/api/v1/analytics/orders` | Monthly order count + on-time rate; `year`, `supplier_id` filters |
| `GET` | `/api/v1/analytics/wards` | Monthly volume; orders by type and region; top 10 wards; `type`, `region` filters |

## Package structure

```
src/mediatrack_api/
  main.py          FastAPI app, router registration, CORS
  config.py        Settings (pydantic-settings, reads .env)
  database.py      Async engine + session factory
  deps.py          FastAPI dependency injectors (SessionDep, get_or_404)
  catalog/
    models.py      Medication, Package, Substance, Document, MedicationDocument
    schemas.py     Pydantic read models
    medications.py /medications router (list, search, detail, packages, docs)
    packages.py    /packages router
    embeddings.py  TEI client (embed + query)
    ingest.py      NPL XML ingest
    ingest_documents.py  SmPC PDF ingest
    embed_medications.py Batch embedding job
  ordering/
    models.py      Ward, Supplier, SupplierPrice, Order, OrderLine, StockCard, StockTransaction
    schemas.py     Pydantic read models + analytics schemas
    router.py      All ordering + analytics endpoints
    seed.py        Synthetic data generator
```

## Checks

```bash
uv run ruff check .
uv run pyright src
uv run pytest          # uses a throwaway Postgres test database
```

## License

© 2026 Daniel Maturana — Source Available, Evaluation and Review Only. See [LICENSE](../../LICENSE).
