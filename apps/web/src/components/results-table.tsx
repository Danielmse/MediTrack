"use client"

import { useState } from "react"
import { ChevronRightIcon } from "lucide-react"

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { loadPackages } from "@/lib/actions"
import type { Medication, MedicationHit, Package } from "@/lib/api"

type Row = Medication | MedicationHit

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
              <TableCell
                colSpan={cols}
                className="text-muted-foreground h-24 text-center"
              >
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
  const [packages, setPackages] = useState<Package[] | null>(null)

  function toggle() {
    const next = !open
    setOpen(next)
    if (next && packages === null) {
      loadPackages(m.nplid, live)
        .then(setPackages)
        .catch(() => setPackages([]))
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
          <TableCell colSpan={cols} className="py-3 pr-4 pl-12">
            <PackageList packages={packages} nplid={m.nplid} />
          </TableCell>
        </TableRow>
      )}
    </>
  )
}

function PackageList({
  packages,
  nplid,
}: {
  packages: Package[] | null
  nplid: string
}) {
  if (packages === null) {
    return <p className="text-muted-foreground text-sm">Loading packages…</p>
  }
  if (packages.length === 0) {
    return <p className="text-muted-foreground text-sm">No packages listed.</p>
  }
  return (
    <div className="flex flex-col gap-1.5 text-sm">
      <p className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
        Packages · {nplid}
      </p>
      {packages.map((p) => (
        <div
          key={p.nplpackid}
          className="flex items-center justify-between gap-4"
        >
          <span>{p.pack_text}</span>
          <span className="flex items-center gap-3">
            <span className={STATUS_STYLE[p.status]}>{p.status}</span>
            {p.withdrawal_date && (
              <span className="text-muted-foreground text-xs tabular-nums">
                {p.withdrawal_date}
              </span>
            )}
            <span
              className={
                p.orderable ? "text-emerald-600" : "text-muted-foreground"
              }
            >
              {p.orderable ? "orderable" : "not orderable"}
            </span>
          </span>
        </div>
      ))}
    </div>
  )
}
