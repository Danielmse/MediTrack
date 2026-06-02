# MediTrack

**Medication management and ordering tool for Swedish care units (vårdenheter)** —
built as a technical take-home for Medovia AB.

## What it does

MediTrack helps ward staff manage medication inventory and ordering workflows,
reducing manual processes and patient-safety risks from outdated stock lists and
email-based ordering. It exposes the full Swedish NPL register as a searchable catalog,
enriches each product with its substance and clinical documentation, and provides a
synthetic ordering layer modelling the ward → supplier → delivery lifecycle.

## Architecture

```
apps/
  api/     FastAPI (async) + PostgreSQL 18 + pgvector  — Python 3.12, uv, SQLAlchemy 2
  web/     Next.js 16 (App Router) + shadcn/ui (Base UI) — TypeScript, Tailwind v4
notebooks/ Data-exploration notebooks that derive the domain model from raw data
scripts/   One-off data-fetch helpers (SmPC PDF downloader)
```

## Data model

Twelve tables across three layers:

**Catalog layer** — Swedish NPL open data (CC BY 4.0)

| Table | Rows | Description |
|---|---|---|
| `medications` | 43,532 | One row per purchasable product (`nplid`) — ATC, form, strength, route, substance FK, 1024-dim embedding |
| `packages` | 198,398 | Orderable SKUs (`nplpackid`); status/orderable derived from `withdrawal_date` |
| `substances` | 2,631 | Active substance lexicon; linked one-to-many from medications |

**Enrichment layer** — Läkemedelsverket SmPC open data (CC BY 4.0)

| Table | Rows | Description |
|---|---|---|
| `documents` | 8,018 | SmPC PDFs deduplicated by URL; text extracted and stored |
| `medication_documents` | 13,142 | Many-to-many link; one SmPC covers multiple product variants |

**Ordering layer** — synthetic data, OpenLMIS-schema-aligned

| Table | Rows | Description |
|---|---|---|
| `wards` | 282 | Swedish care units — avdelning, mottagning, IVA, vårdcentral, äldreboende, akuten |
| `suppliers` | 12 | Pharmaceutical distributors with avg transit days |
| `supplier_prices` | 63,120 | Volume-tiered price catalog per supplier × package × qty break |
| `orders` | 24,097 | 3 years (2022–2024) with full lifecycle timestamps, on_time, shipment mode |
| `order_lines` | 225,760 | Qty ordered/shipped/delivered, locked unit price, backorder flag |
| `stock_cards` | 11,407 | Current on-hand per ward × package, with par_level and max_level |
| `stock_transactions` | 11,394 | Immutable movement log; signed quantity (positive = in, negative = out) |

## Getting started

```bash
# 1. Start the stack
docker compose up -d            # PostgreSQL 18 + SeaweedFS S3 + Qwen3 embedding service

# 2. Backend
cd apps/api
uv sync --extra dev
uv run alembic upgrade head
uv run fastapi dev src/mediatrack_api/main.py   # → http://127.0.0.1:8000/docs

# 3. Load the catalog (raw NPL data not committed — see notebooks/README.md)
uv run python -m mediatrack_api.catalog.ingest ../../raw_data/npl
uv run python -m mediatrack_api.catalog.ingest_documents ../../raw_data/documents
uv run python -m mediatrack_api.catalog.embed_medications

# 4. Seed the ordering layer (no external data needed — fully synthetic)
uv run python -m mediatrack_api.ordering.seed

# 5. Frontend (separate terminal)
cd apps/web && npm install
npm run dev                     # → http://localhost:3000
```

Set `NEXT_PUBLIC_API_URL` in `apps/web/.env.local` to point at the API host/port.

## API

**Catalog**

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/medications` | List — `q`, `atc`, `form`, `route`, `has_substance`, `has_docs`, `has_packages` |
| `GET` | `/api/v1/medications/search` | Semantic search over embeddings; returns hits with relevance score |
| `GET` | `/api/v1/medications/{nplid}` | Single medication |
| `GET` | `/api/v1/medications/{nplid}/packages` | Packages; optional `live` filter |
| `GET` | `/api/v1/medications/{nplid}/details` | Substance name + linked SmPC documents |

**Ordering**

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/wards` | List — `region`, `type` filters |
| `GET` | `/api/v1/wards/{id}/stock` | Stock cards (on-hand, par_level, max_level) |
| `GET` | `/api/v1/wards/{id}/orders` | Orders for a ward, newest first |
| `GET` | `/api/v1/wards/{id}/transactions` | Stock movement log, filterable by package |
| `GET` | `/api/v1/suppliers` | All distributors |
| `GET` | `/api/v1/orders` | List — `ward_id`, `supplier_id`, `status` filters |
| `GET` | `/api/v1/orders/{id}` | Order detail with all line items |

## Checks

```bash
cd apps/api && uv run ruff check . && uv run pyright src && uv run pytest
cd apps/web  && npx tsc --noEmit && npx eslint src
```

## Data sources and licenses

| Data | Source | License |
|---|---|---|
| NPL medication register | [Läkemedelsverket öppna data](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data) | CC BY 4.0 |
| SmPC product documents | [Läkemedelsverket produktdokument](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data/produktdokument-for-lakemedel-som-oppen-data) | CC BY 4.0 |
| Embedding model | [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Apache 2.0 |
| Ordering synthetic data | Generated — distributions calibrated from CAPO procurement data and USAID SCMS shipment records | N/A |
| Source code | This repository | Apache 2.0 |

Raw NPL and SmPC data are not committed. See [`notebooks/README.md`](notebooks/README.md) for placement instructions.
