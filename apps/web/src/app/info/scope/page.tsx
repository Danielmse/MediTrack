// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type React from "react"
import type { Metadata } from "next"

import Link from "next/link"
import { InfoTabs } from "@/components/info-tabs"

export const metadata: Metadata = { title: "Info · Scope" }

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">{title}</h2>
      <div className="text-sm leading-relaxed text-foreground/90 flex flex-col gap-2">{children}</div>
    </section>
  )
}

export default function ScopePage() {
  return (
    <div className="h-full flex flex-col">
      <div className="flex h-12 shrink-0 items-center border-b px-4">
        <InfoTabs active="scope" />
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        <div className="max-w-2xl mx-auto px-8 py-10 flex flex-col gap-8">

          <h1 className="text-2xl font-bold tracking-tight">Scope &amp; regulatory posture</h1>

          <Section title="What it is">
            <p>
              A retrieval and ordering interface over the Swedish medication catalog. The AI component
              is a self-hosted semantic search (Qwen3-Embedding-0.6B via TEI) that ranks catalog
              entries by similarity to a free-text query. It retrieves and ranks existing records;
              it does not interpret patient data or generate clinical advice.
            </p>
          </Section>

          <Section title="Intended purpose">
            <p>
              Help ward staff locate medications in the NPL catalog and view associated approved
              regulatory text (SmPC). Clinical and prescribing decisions remain solely with the
              licensed professional.
            </p>
          </Section>

          <Section title="Medical device status">
            <p>
              On this intended purpose, MediTrack is <strong>not a medical device</strong> under
              Regulation (EU) 2017/745 (MDR) — it performs retrieval/display of reference
              information, not diagnosis, treatment, or patient-specific decision support
              (cf. MDCG 2019-11).
            </p>
          </Section>

          <Section title="AI Act status">
            <p>
              Not a high-risk AI system under Regulation (EU) 2024/1689: it falls within no
              Annex III category and is not a safety component of an MDR device requiring
              third-party conformity assessment (Art. 6(1)). The human-decides design is
              consistent with Art. 6(3) and Recital 53; a non-high-risk self-assessment is
              documented per Art. 6(4). AI literacy considerations (Art. 4) are addressed in
              operator documentation.
            </p>
          </Section>

          <Section title="Data &amp; privacy">
            <p>
              Catalog and clinical text are public regulatory data from Läkemedelsverket (NPL
              register, SmPC open data). The ordering/stock layer is synthetic, calibrated from
              public procurement datasets. No patient data is processed; no GDPR special-category
              (Art. 9) data is involved.
            </p>
          </Section>

          <Section title="Status">
            <p>
              Demonstration / portfolio project. Not placed on the market or put into service
              for clinical use.
            </p>
          </Section>

          <Section title="Repository">
            <p>
              Source code available for review and evaluation at{" "}
              <Link
                href="https://github.com/Danielmse/MediTrack"
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-foreground transition-colors"
              >
                github.com/Danielmse/MediTrack
              </Link>
              . Source available — evaluation and review only. Commercial or production use
              requires explicit written consent. See{" "}
              <Link
                href="https://github.com/Danielmse/MediTrack/blob/main/LICENSE"
                target="_blank"
                rel="noopener noreferrer"
                className="underline hover:text-foreground transition-colors"
              >
                LICENSE
              </Link>{" "}
              for full terms.
            </p>
            <p className="text-xs text-muted-foreground">
              © 2026 Daniel Maturana. Third-party components retain their original licences.
            </p>
          </Section>

        </div>
      </div>
    </div>
  )
}
