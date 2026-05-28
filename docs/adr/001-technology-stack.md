# ADR-001: Technology stack

- Status: Accepted
- Date: 2026-05-28

## Context

We need a stack that is industry-standard, modern, and secure, and that lets us
move quickly on both the data/domain work and the optional AI features (semantic
search over medications).

## Decision

**Backend** — Python 3.12, FastAPI (async), SQLAlchemy 2.0 (async) + Alembic,
Pydantic v2.

**Database** — PostgreSQL 18 + pgvector (vector similarity search for the AI
features).

**Frontend** (later) — Next.js 15 (App Router) + TypeScript + Tailwind + shadcn/ui.

**Integration & auth** — FastAPI generates the OpenAPI contract, consumed by a
typed frontend client. Auth is self-hosted; no external identity provider.

### Versions

Floors; exact versions are pinned in lockfiles.

| Component | Version |
| --- | --- |
| PostgreSQL | 18 |
| pgvector | ≥ 0.8.2 (0.8.0/0.8.1 carry CVE-2026-3172) |
| FastAPI | ≥ 0.126 (Pydantic-v2-only) |
| Pydantic | ≥ 2.11 |
| SQLAlchemy | ≥ 2.0.36 |
| Alembic | ≥ 1.16 |
| asyncpg | ≥ 0.30 |

Local Postgres runs from the `pgvector/pgvector:pg18` image.

## Rationale

- FastAPI + SQLAlchemy 2.0 + Pydantic v2 is the modern, well-typed Python stack,
  with automatic OpenAPI generation that gives the frontend a real contract.
- PostgreSQL + pgvector keeps vectors next to the relational data — a direct path
  to the optional semantic-search features without a separate vector database.
- Next.js + shadcn/ui is the industry-standard React stack; shadcn copies
  components into the repo (no UI-framework runtime lock-in), and self-hosted auth
  keeps the security surface under our control.

## Consequences

- Two languages (Python + TypeScript) — the OpenAPI contract is the source of
  truth that keeps them in sync.
- pgvector is pinned to ≥ 0.8.2 for the security fix.

## Alternatives considered

- **Go backend**: solid, but Python's pgvector / AI ecosystem fits the optional
  features better.
- **Separate vector database** for embeddings: rejected — unnecessary at this
  scale; pgvector co-locates vectors with the data.
