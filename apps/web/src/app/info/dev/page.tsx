// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type React from "react"
import type { Metadata } from "next"

import { InfoTabs } from "@/components/info-tabs"

export const metadata: Metadata = { title: "Info · Development" }

function Section({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">{title}</h2>
      <div className="text-sm leading-relaxed text-foreground/90 flex flex-col gap-2">{children}</div>
    </section>
  )
}

export default function DevPage() {
  return (
    <div className="h-full flex flex-col">
      <div className="flex h-12 shrink-0 items-center border-b px-4">
        <InfoTabs active="dev" />
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        <div className="max-w-2xl mx-auto px-8 py-10 flex flex-col gap-8">

          <h1 className="text-2xl font-bold tracking-tight">Development</h1>

          <Section title="Features">
            <p>
              Semantic search over 43k NPL products ranked by cosine similarity. Active filters
              (form, route, substance, docs, packages) are resolved as an eligible set before
              vector ranking so results always respect the UI state.
            </p>
            <p>
              Full medication catalog with substance names, SmPC text, and orderable package list.
              Ward management with per-package stock cards, par levels, and order history.
              Order lifecycle tracking from draft to delivered with line-item detail and
              product names resolved from the catalog.
            </p>
            <p>
              Analytics dashboard with two tabs (Orders / Wards): monthly volume area charts,
              bar charts for ward type and region distribution, and KPI cards built on
              shadcn ChartContainer over Recharts.
            </p>
          </Section>

          <Section title="Technology">
            <p>
              Backend: FastAPI (async) · Python 3.12 · SQLAlchemy 2.0 · Alembic · asyncpg ·
              Pydantic v2 · uv. Database: PostgreSQL 18 · pgvector (HNSW cosine index) ·
              SeaweedFS S3 for blob storage.
            </p>
            <p>
              AI: Qwen3-Embedding-0.6B (Apache 2.0) via Hugging Face Text Embeddings Inference.
              One 1024-dim vector per medication, encoding identity, substance, and a
              2000-character indication-anchored excerpt from the linked SmPC.
            </p>
            <p>
              Frontend: Next.js 16 (App Router) · React 19 · TypeScript · Tailwind v4 ·
              shadcn/ui on Base UI · Recharts. All pages are server-rendered; URL search
              params drive filter and pagination state with no client-side API calls.
            </p>
          </Section>

          <Section title="Roadmap" />

          <Section title="Stock prediction model">
            <p>
              A supervised model trained on three years of order history to forecast restocking
              dates and quantities per ward × package combination. Outputs surface in stock card
              views and the analytics dashboard as predicted depletion dates and suggested order
              quantities.
            </p>
          </Section>

          <Section title="Agentic capabilities">
            <p>
              An LLM-driven layer covering analytics, operational assistance, and proactive
              automation — answering natural-language queries over live data, surfacing anomalies
              and recommendations, drafting reorder proposals, and triggering workflows on behalf
              of the user. Following regulatory requirements, all actions that modify state are
              gated behind explicit user confirmation.
            </p>
          </Section>

          <Section title="Authentication and order writes">
            <p>
              Self-hosted auth with role-based access (ward staff, pharmacy, admin). Create,
              submit, and confirm orders from the UI; stock cards updated on delivery
              confirmation; supplier acknowledgement flow.
            </p>
          </Section>

          <Section title="Stock alerts">
            <p>
              Automated below-par notifications with suggested reorder quantities based on par
              level, consumption history, and prediction model output. Swedish UI localisation —
              date and number formatting already uses sv-SE locale; remaining labels to be
              translated.
            </p>
          </Section>

          <Section title="Order placing">
            <p>
              End-to-end order creation flow from the ward view — select below-par items, confirm
              quantities against supplier price catalog, submit for approval, and track through
              the full delivery lifecycle without leaving the application.
            </p>
          </Section>

          <Section title="Security and resilience">
            <p>
              End-to-end TLS, API rate limiting, audit logging for all state-modifying actions,
              and secrets management via a dedicated vault. High-availability database with
              automated backups and point-in-time recovery. Structured observability — metrics,
              traces, and alerting — to support SLA commitments.
            </p>
          </Section>

          <Section title="External data integration">
            <p>
              Direct synchronisation with external data sources — live NPL register updates from
              Läkemedelsverket, supplier ERP systems for real-time price and availability, and
              hospital information systems for ward-level consumption data.
            </p>
          </Section>

          <Section title="Cloud deployment">
            <p>
              Production deployment on a secure cloud platform with full compliance —
              GDPR-aligned EU hosting, infrastructure as code, automated CI/CD, and environment
              isolation (dev / staging / prod).
            </p>
          </Section>

        </div>
      </div>
    </div>
  )
}
