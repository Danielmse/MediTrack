# MediTrack

**Medication management and ordering tool for care units** — built as a technical assignment for Medovia.

## Overview

MediTrack is an internal tool designed to help vårdpersonal manage medication inventory and ordering workflows at a care unit (vårdenhet). The goal is to reduce manual processes and patient safety risks caused by outdated lists and email-based ordering.

This project is a fullstack application that demonstrates:

- Clean data modeling based on real Swedish medication data (NPL)
- A practical ordering workflow with status tracking
- Inventory logic with low-stock warnings
- A usable interface for stressed healthcare workers

## Status

Under active development as part of a technical interview process.

**Implemented** — the backend medication register: async FastAPI + PostgreSQL (18 / pgvector), the `Medication` domain model with Alembic migrations, an idempotent ingest of the NPL dataset (~43.5k products), and a REST API to list, filter, and fetch medications, covered by an async test suite.

**Next** — orderable packages and stock, the ordering workflow, and the frontend.

## Data Sources & Licenses

### Code
All original source code in this repository is licensed under the **Apache License 2.0**.  
See the [LICENSE](LICENSE) file for the full text.

### Data
MediTrack uses transformed data from **Läkemedelsverkets Nationella produktregister för läkemedel (NPL)**.

- **Source**: [Läkemedelsverket Open Data](https://www.lakemedelsverket.se/sv/om-webbplatsen/oppna-data)
- **License**: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.sv)
- **Attribution**: "Data from Läkemedelsverket. Original data available under CC BY 4.0."

**Important notes:**
- The raw NPL XML export is **not** committed to this repository.
- The data has been normalized and simplified for the needs of a care unit inventory system.

Full attribution and licensing details are also available in the [NOTICE](NOTICE) file.

## Getting Started

The backend lives in [`apps/api/`](apps/api/README.md), which documents running PostgreSQL, applying migrations, loading the register, and starting the API. In short:

```bash
docker compose up -d db
cd apps/api && uv sync --extra dev && uv run alembic upgrade head
uv run fastapi dev src/mediatrack_api/main.py   # http://127.0.0.1:8000/docs
```

## License

- **Source code**: Apache 2.0  
- **Medication data**: CC BY 4.0 (Läkemedelsverket)

See [LICENSE](LICENSE) and [NOTICE](NOTICE) for details.
