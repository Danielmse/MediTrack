"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { useState } from "react"
import Link from "next/link"
import { ChevronDownIcon, ChevronRightIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { loadExpanded, type ExpandedData } from "@/lib/actions"
import type { MedicationDocument, MedicationHit, Medication, Package } from "@/lib/api"

type Row = Medication | MedicationHit

const COLLAPSED_LINES = "line-clamp-3"

const PKG_STATUS: Record<Package["status"], { label: string; className: string }> = {
  active:    { label: "Active",     className: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  scheduled: { label: "Scheduled",  className: "bg-amber-50 text-amber-700 border-amber-200" },
  withdrawn: { label: "Withdrawn",  className: "bg-muted text-muted-foreground line-through" },
}

export function ResultsTable({
  rows,
  withMatch,
  live,
  minRows = 20,
}: {
  rows: Row[]
  withMatch: boolean
  live: boolean | undefined
  minRows?: number
}) {
  return (
    <div className="flex-1 overflow-y-auto min-h-0">
      <Table>
        <TableHeader className="sticky top-0 z-10 bg-background">
          <TableRow className="hover:bg-transparent">
            <TableHead className="w-[220px]">Name</TableHead>
            <TableHead className="w-[160px]">Substance</TableHead>
            <TableHead className="w-[90px]">ATC</TableHead>
            <TableHead className="w-[160px]">Form</TableHead>
            <TableHead className="w-[100px]">Strength</TableHead>
            <TableHead>Route</TableHead>
            {withMatch && <TableHead className="w-[64px] text-right">Match</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((m) => (
            <MedicationRow key={m.nplid} m={m} withMatch={withMatch} live={live} />
          ))}
          {rows.length === 0 && (
            <TableRow>
              <TableCell colSpan={withMatch ? 7 : 6} className="h-32 text-center text-muted-foreground">

                No medications match.
              </TableCell>
            </TableRow>
          )}
          {Array.from({ length: Math.max(0, minRows - rows.length) }).map((_, i) => (
            <TableRow key={`fill-${i}`} className="pointer-events-none hover:bg-transparent">
              <TableCell colSpan={withMatch ? 7 : 6} />
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

function MedicationRow({ m, withMatch, live }: { m: Row; withMatch: boolean; live: boolean | undefined }) {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState<ExpandedData | null>(null)
  const cols = withMatch ? 7 : 6

  function toggle() {
    const next = !open
    setOpen(next)
    if (next && data === null) {
      loadExpanded(m.nplid, live)
        .then(setData)
        .catch(() => setData({ details: { substance: null, documents: [] }, packages: [] }))
    }
  }

  return (
    <>
      <TableRow className="cursor-pointer" onClick={toggle}>
        <TableCell>
          <span className="flex items-center gap-2">
            <ChevronRightIcon className={`size-3.5 shrink-0 text-muted-foreground transition-transform ${open ? "rotate-90" : ""}`} />
            <span className="font-medium">{m.name}</span>
          </span>
        </TableCell>
        <TableCell className="text-muted-foreground">{m.substance_name ?? "—"}</TableCell>
        <TableCell className="text-muted-foreground tabular-nums">{m.atc}</TableCell>
        <TableCell className="text-muted-foreground">{m.form_name}</TableCell>
        <TableCell className="tabular-nums">{m.strength ?? "—"}</TableCell>
        <TableCell className="text-muted-foreground">{m.route ?? "—"}</TableCell>
        {withMatch && (
          <TableCell className="text-right tabular-nums text-muted-foreground">
            {Math.round((m as MedicationHit).score * 100)}%
          </TableCell>
        )}
      </TableRow>

      {open && (
        <TableRow className="bg-muted/50 hover:bg-muted/50">
          <TableCell colSpan={cols} className="py-4 pl-9 pr-4">
            {data === null ? (
              <p className="text-sm text-muted-foreground">Loading…</p>
            ) : (
              <div className="max-w-4xl">
                <ExpandedPanel data={data} nplid={m.nplid} />
              </div>
            )}
          </TableCell>
        </TableRow>
      )}
    </>
  )
}

function ExpandedPanel({ data, nplid }: { data: ExpandedData; nplid: string }) {
  return (
    <div className="grid grid-cols-1 gap-10 md:grid-cols-2">
      {/* Left — packages */}
      <section className="flex flex-col gap-3">
        <p className="border-b pb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Förpackningar · {nplid}
        </p>
        {data.packages.length === 0 ? (
          <p className="text-sm text-muted-foreground">No packages for current status filter.</p>
        ) : (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {data.packages.map((p) => (
              <div key={p.nplpackid} className="flex items-center justify-between gap-2">
                <span className="text-sm">{p.pack_text}</span>
                <span className="flex shrink-0 items-center gap-1.5">
                  <Badge variant="outline" className={`text-xs ${PKG_STATUS[p.status].className}`}>
                    {PKG_STATUS[p.status].label}
                  </Badge>
                  {p.withdrawal_date && (
                    <span className="text-xs text-muted-foreground tabular-nums">{p.withdrawal_date}</span>
                  )}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Right — SmPC */}
      <section className="flex flex-col gap-3">
        <p className="border-b pb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
          Produktresumé (SmPC)
        </p>
        {data.details.documents.length === 0 ? (
          <p className="text-sm text-muted-foreground">No SmPC available in open data.</p>
        ) : (
          <div className="max-h-72 overflow-y-auto flex flex-col gap-4">
            {data.details.documents.map((doc) => (
              <DocumentPanel key={doc.id} doc={doc} />
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function DocumentPanel({ doc }: { doc: MedicationDocument }) {
  const [expanded, setExpanded] = useState(false)
  const text = doc.text ?? ""

  return (
    <div className="flex flex-col gap-1.5">
      <p className="text-xs text-muted-foreground">
        {doc.name} · {doc.language}
        {doc.version_date && <span className="ml-1 tabular-nums">· {doc.version_date}</span>}
      </p>
      {text ? (
        <>
          <p className={`text-sm leading-relaxed whitespace-pre-wrap ${expanded ? "" : COLLAPSED_LINES}`}>
            {text}
          </p>
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); setExpanded((v) => !v) }}
            className="inline-flex items-center gap-1 self-start text-xs text-muted-foreground transition-colors hover:text-foreground"
          >
            <ChevronDownIcon className={`size-3 transition-transform ${expanded ? "rotate-180" : ""}`} />
            {expanded ? "Visa mindre" : "Visa mer"}
          </button>
        </>
      ) : (
        <p className="text-sm text-muted-foreground">No text available.</p>
      )}
    </div>
  )
}
