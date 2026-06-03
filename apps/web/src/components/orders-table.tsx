"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { useState } from "react"
import Link from "next/link"
import { ChevronRightIcon } from "lucide-react"

import { OrderStatusBadge } from "@/components/order-status-badge"
import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { loadOrderExpanded, type OrderExpanded } from "@/lib/ordering-actions"
import type { Order } from "@/lib/api"

export function OrdersTable({ orders, minRows = 20 }: { orders: Order[]; minRows?: number }) {
  return (
    <div className="flex-1 overflow-y-auto min-h-0">
      <Table>
        <TableHeader className="sticky top-0 z-10 bg-background">
          <TableRow className="hover:bg-transparent">
            <TableHead className="w-[180px]">Reference</TableHead>
            <TableHead className="w-[110px]">Status</TableHead>
            <TableHead className="w-[72px]">Ward</TableHead>
            <TableHead className="w-[100px]">Created</TableHead>
            <TableHead className="w-[100px]">Expected</TableHead>
            <TableHead className="w-[72px]">On time</TableHead>
            <TableHead>Mode</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {orders.map((o) => <OrderRow key={o.id} order={o} />)}
          {orders.length === 0 && (
            <TableRow>
              <TableCell colSpan={7} className="h-32 text-center text-muted-foreground">
                No orders match.
              </TableCell>
            </TableRow>
          )}
          {Array.from({ length: Math.max(0, minRows - orders.length) }).map((_, i) => (
            <TableRow key={`fill-${i}`} className="pointer-events-none hover:bg-transparent">
              <TableCell colSpan={7} />
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

function OrderRow({ order }: { order: Order }) {
  const [open, setOpen] = useState(false)
  const [data, setData] = useState<OrderExpanded | null>(null)

  function toggle() {
    const next = !open
    setOpen(next)
    if (next && data === null) {
      loadOrderExpanded(order.id)
        .then(setData)
        .catch(() => setData({ lines: [], total_value: 0, backorder_count: 0 }))
    }
  }

  return (
    <>
      <TableRow className="cursor-pointer" onClick={toggle}>
        <TableCell>
          <span className="flex items-center gap-2">
            <ChevronRightIcon className={`size-3.5 shrink-0 text-muted-foreground transition-transform ${open ? "rotate-90" : ""}`} />
            <span className="font-mono text-sm">{order.reference_no}</span>
          </span>
        </TableCell>
        <TableCell><OrderStatusBadge status={order.status} /></TableCell>
        <TableCell className="text-sm tabular-nums text-muted-foreground">#{order.ward_id}</TableCell>
        <TableCell className="text-sm tabular-nums text-muted-foreground">
          {new Date(order.created_at).toLocaleDateString("sv-SE")}
        </TableCell>
        <TableCell className="text-sm tabular-nums text-muted-foreground">
          {order.expected_delivery_date ?? "—"}
        </TableCell>
        <TableCell>
          {order.on_time == null
            ? <span className="text-muted-foreground">—</span>
            : order.on_time
            ? <span className="text-xs text-emerald-600">On time</span>
            : <span className="text-xs text-red-500">Late</span>}
        </TableCell>
        <TableCell className="text-sm text-muted-foreground">{order.shipment_mode ?? "—"}</TableCell>
      </TableRow>

      {open && (
        <TableRow className="bg-muted/50 hover:bg-muted/50">
          <TableCell colSpan={7} className="py-4 pl-9 pr-4">
            {data === null ? (
              <p className="text-sm text-muted-foreground">Loading…</p>
            ) : (() => {
              const totalQty = data.lines.reduce((s, l) => s + l.quantity_ordered, 0)
              const avgPrice = totalQty > 0 ? data.total_value / totalQty : 0
              return (
                <div className="max-w-4xl flex flex-wrap items-center gap-6">
                  <div>
                    <p className="text-xs text-muted-foreground">Products</p>
                    <p className="tabular-nums text-sm font-medium">{data.lines.length}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Qty</p>
                    <p className="tabular-nums text-sm font-medium">{totalQty.toLocaleString("sv-SE")}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Avg price</p>
                    <p className="tabular-nums text-sm font-medium">
                      {avgPrice.toLocaleString("sv-SE", { minimumFractionDigits: 2 })} SEK
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground">Total</p>
                    <p className="tabular-nums text-sm font-medium">
                      {data.total_value.toLocaleString("sv-SE", { minimumFractionDigits: 2 })} SEK
                    </p>
                  </div>
                  <Button
                    size="sm"
                    className="ml-auto"
                    nativeButton={false}
                    render={<Link href={`/orders/${order.id}`} onClick={(e) => e.stopPropagation()} />}
                  >
                    View order
                  </Button>
                </div>
              )
            })()}
          </TableCell>
        </TableRow>
      )}
    </>
  )
}
