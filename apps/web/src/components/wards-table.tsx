"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { useState } from "react"
import Link from "next/link"
import { ChevronRightIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { OrderStatusBadge } from "@/components/order-status-badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { loadWardExpanded, type WardExpanded } from "@/lib/ordering-actions"
import type { Ward } from "@/lib/api"

const TYPE_STYLE: Record<Ward["type"], string> = {
  avdelning:   "bg-blue-50 text-blue-700 border-blue-200",
  mottagning:  "bg-violet-50 text-violet-700 border-violet-200",
  iva:         "bg-red-50 text-red-700 border-red-200",
  vardcentral: "bg-teal-50 text-teal-700 border-teal-200",
  aldreboende: "bg-orange-50 text-orange-700 border-orange-200",
  akuten:      "bg-rose-50 text-rose-700 border-rose-200",
}

const TYPE_LABEL: Record<Ward["type"], string> = {
  avdelning:   "Avdelning",
  mottagning:  "Mottagning",
  iva:         "IVA",
  vardcentral: "Vårdcentral",
  aldreboende: "Äldreboende",
  akuten:      "Akuten",
}

export function WardsTable({ wards, minRows = 20 }: { wards: Ward[]; minRows?: number }) {
  return (
    <div className="flex-1 overflow-y-auto min-h-0">
      <Table>
        <TableHeader className="sticky top-0 z-10 bg-background">
          <TableRow className="hover:bg-transparent">
            <TableHead>Name</TableHead>
            <TableHead className="w-[110px]">Code</TableHead>
            <TableHead className="w-[160px]">Specialty</TableHead>
            <TableHead className="w-[160px]">Region</TableHead>
            <TableHead className="w-[52px] text-right">Beds</TableHead>
            <TableHead className="w-[120px] text-right">Type</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {wards.map((w) => <WardRow key={w.id} ward={w} />)}
          {wards.length === 0 && (
            <TableRow>
              <TableCell colSpan={6} className="h-32 text-center text-muted-foreground">
                No wards match.
              </TableCell>
            </TableRow>
          )}
          {Array.from({ length: Math.max(0, minRows - wards.length) }).map((_, i) => (
            <TableRow key={`fill-${i}`} className="pointer-events-none hover:bg-transparent">
              <TableCell colSpan={6} />
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

function WardRow({ ward }: { ward: Ward }) {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState<WardExpanded | null>(null)

  function toggle() {
    const next = !open
    setOpen(next)
    if (next && data === null) {
      loadWardExpanded(ward.id)
        .then(setData)
        .catch(() => setData({ stock: [], below_par: 0, recent_orders: { items: [], total: 0, limit: 5, offset: 0 } }))
    }
  }

  return (
    <>
      <TableRow className="cursor-pointer" onClick={toggle}>
        <TableCell>
          <span className="flex items-center gap-2">
            <ChevronRightIcon className={`size-3.5 shrink-0 text-muted-foreground transition-transform ${open ? "rotate-90" : ""}`} />
            <span className="font-medium">{ward.name}</span>
          </span>
        </TableCell>
        <TableCell className="font-mono text-xs text-muted-foreground">{ward.code}</TableCell>
        <TableCell className="text-muted-foreground">{ward.specialty ?? "—"}</TableCell>
        <TableCell>{ward.region}</TableCell>
        <TableCell className="text-right tabular-nums">{ward.bed_count ?? "—"}</TableCell>
        <TableCell className="text-right">
          <Badge variant="outline" className={`text-xs ${TYPE_STYLE[ward.type]}`}>
            {TYPE_LABEL[ward.type]}
          </Badge>
        </TableCell>
      </TableRow>

      {open && (
        <TableRow className="bg-muted/50 hover:bg-muted/50">
          <TableCell colSpan={6} className="py-4 pl-9 pr-4">
            {data === null ? (
              <p className="text-sm text-muted-foreground">Loading…</p>
            ) : (
              <div className="max-w-4xl grid grid-cols-1 gap-10 md:grid-cols-2">
                <section className="flex flex-col gap-3">
                  <p className="border-b pb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                    Stock
                  </p>
                  <div className="flex items-center gap-3 text-sm">
                    <span>{data.stock.length} packages</span>
                    {data.below_par > 0
                      ? <span className="text-amber-600">{data.below_par} below par</span>
                      : <span className="text-emerald-600">All above par</span>}
                  </div>
                  {data.stock.filter(s => s.par_level != null && s.quantity_on_hand < s.par_level!).slice(0, 3).map(s => (
                    <div key={s.nplpackid} className="flex items-center justify-between gap-4">
                      <span className="flex flex-col min-w-0">
                        <span className="text-sm truncate">{s.medication_name ?? s.nplpackid}</span>
                        {s.medication_name && <span className="font-mono text-xs text-muted-foreground">{s.nplpackid}</span>}
                      </span>
                      <span className="text-xs text-amber-600 tabular-nums shrink-0">{s.quantity_on_hand} / {s.par_level}</span>
                    </div>
                  ))}
                </section>

                <section className="flex flex-col gap-3">
                  <p className="border-b pb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                    Recent orders · {data.recent_orders.total.toLocaleString()} total
                  </p>
                  {data.recent_orders.items.length === 0
                    ? <p className="text-sm text-muted-foreground">No orders.</p>
                    : data.recent_orders.items.map(o => (
                      <div key={o.id} className="flex items-center justify-between gap-4">
                        <span className="font-mono text-xs text-muted-foreground">{o.reference_no}</span>
                        <div className="flex items-center gap-2">
                          <OrderStatusBadge status={o.status} />
                          <span className="text-xs text-muted-foreground tabular-nums">
                            {new Date(o.created_at).toLocaleDateString("sv-SE")}
                          </span>
                        </div>
                      </div>
                    ))
                  }
                </section>

                <Button
                  size="sm"
                  className="w-fit"
                  nativeButton={false}
                  render={<Link href={`/wards/${ward.id}`} onClick={(e) => e.stopPropagation()} />}
                >
                  View ward
                </Button>
              </div>
            )}
          </TableCell>
        </TableRow>
      )}
    </>
  )
}
