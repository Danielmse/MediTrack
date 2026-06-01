"use client"

import { useState } from "react"
import { ChevronDownIcon, ChevronRightIcon } from "lucide-react"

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

// Lines shown in the collapsed preview.
const COLLAPSED_LINES = "line-clamp-3"
// Height of the expanded scrollable box.
const EXPANDED_HEIGHT = "max-h-60"

const STATUS_STYLE: Record<Package["status"], string> = {
  active: "text-emerald-600",
  scheduled: "text-amber-600",
  withdrawn: "text-muted-foreground line-through",
}

export function ResultsTable({
  rows,
  withMatch,
  live,
}: {
  rows: Row[]
  withMatch: boolean
  live: boolean | undefined
}) {
  const cols = withMatch ? 6 : 5
  return (
    <div className="overflow-hidden rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Name</TableHead>
            <TableHead>ATC</TableHead>
            <TableHead>Form</TableHead>
            <TableHead>Strength</TableHead>
            <TableHead>Route</TableHead>
            {withMatch && <TableHead className="text-right">Match</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map((m) => (
            <MedicationRow key={m.nplid} m={m} cols={cols} withMatch={withMatch} live={live} />
          ))}
          {rows.length === 0 && (
            <TableRow>
              <TableCell colSpan={cols} className="text-muted-foreground h-24 text-center">
                No medications match.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  )
}

function MedicationRow({
  m,
  cols,
  withMatch,
  live,
}: {
  m: Row
  cols: number
  withMatch: boolean
  live: boolean | undefined
}) {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState<ExpandedData | null>(null)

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
        <TableCell className="font-medium">
          <span className="inline-flex items-center gap-1.5">
            <ChevronRightIcon
              className={`text-muted-foreground size-4 shrink-0 transition-transform ${open ? "rotate-90" : ""}`}
            />
            {m.name}
          </span>
        </TableCell>
        <TableCell className="text-muted-foreground tabular-nums">{m.atc}</TableCell>
        <TableCell>{m.form_name}</TableCell>
        <TableCell>{m.strength ?? "—"}</TableCell>
        <TableCell>{m.route ?? "—"}</TableCell>
        {withMatch && (
          <TableCell className="text-muted-foreground text-right tabular-nums">
            {Math.round((m as MedicationHit).score * 100)}%
          </TableCell>
        )}
      </TableRow>
      {open && (
        <TableRow className="bg-muted/30 hover:bg-muted/30">
          <TableCell colSpan={cols} className="py-4 pr-4 pl-10">
            {data === null ? (
              <p className="text-muted-foreground text-sm">Loading…</p>
            ) : (
              <ExpandedPanel data={data} nplid={m.nplid} />
            )}
          </TableCell>
        </TableRow>
      )}
    </>
  )
}

function ExpandedPanel({ data, nplid }: { data: ExpandedData; nplid: string }) {
  return (
    <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
      {/* Left — substance + packages */}
      <div className="flex flex-col gap-5">
        <section>
          <SectionLabel>Substans</SectionLabel>
          {data.details.substance ? (
            <p className="text-sm">
              {data.details.substance.name_sv}
              {data.details.substance.name_en &&
                data.details.substance.name_en !== data.details.substance.name_sv && (
                  <span className="text-muted-foreground ml-2">
                    ({data.details.substance.name_en})
                  </span>
                )}
            </p>
          ) : (
            <p className="text-muted-foreground text-sm">
              Ej registrerad i NPL-substansregistret
            </p>
          )}
        </section>

        <section>
          <SectionLabel>Förpackningar · {nplid}</SectionLabel>
        {data.packages.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            Inga förpackningar matchar aktuellt statusfilter
          </p>
        ) : (
          <div className="flex flex-col gap-1.5 text-sm">
            {data.packages.map((p) => (
              <div key={p.nplpackid} className="flex flex-wrap items-center gap-2">
                <span>{p.pack_text}</span>
                <span className={`text-xs ${STATUS_STYLE[p.status]}`}>{p.status}</span>
                <span className={`text-xs ${p.orderable ? "text-emerald-600" : "text-muted-foreground"}`}>
                  {p.orderable ? "orderable" : "not orderable"}
                </span>
                {p.withdrawal_date && (
                  <span className="text-muted-foreground text-xs tabular-nums">
                    {p.withdrawal_date}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
        </section>
      </div>

      {/* Right — Produktresumé */}
      <section>
        <SectionLabel>Produktresumé (SmPC)</SectionLabel>
        {data.details.documents.length === 0 ? (
          <p className="text-muted-foreground text-sm">
            Ingen produktresumé tillgänglig i öppna data
          </p>
        ) : (
          <div className="flex flex-col gap-4">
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
      <p className="text-muted-foreground text-xs">
        {doc.name} · {doc.language}
        {doc.version_date && (
          <span className="ml-1 tabular-nums">· {doc.version_date}</span>
        )}
      </p>
      {text ? (
        <>
          {expanded ? (
            <div
              className={`${EXPANDED_HEIGHT} overflow-y-auto rounded-md border px-3 py-2 text-sm leading-relaxed whitespace-pre-wrap`}
            >
              {text}
            </div>
          ) : (
            <div className="relative">
              <p className={`${COLLAPSED_LINES} text-sm leading-relaxed whitespace-pre-wrap`}>
                {text}
              </p>
              <div className="from-muted/30 pointer-events-none absolute bottom-0 left-0 right-0 h-5 bg-gradient-to-t to-transparent" />
            </div>
          )}
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); setExpanded((v) => !v) }}
            className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 self-start text-xs transition-colors"
          >
            <ChevronDownIcon
              className={`size-3 transition-transform ${expanded ? "rotate-180" : ""}`}
            />
            {expanded ? "Visa mindre" : "Visa mer"}
          </button>
        </>
      ) : (
        <p className="text-muted-foreground text-sm">Ingen text tillgänglig.</p>
      )}
    </div>
  )
}

function SectionLabel({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-muted-foreground mb-1.5 text-xs font-medium tracking-wide uppercase">
      {children}
    </p>
  )
}
