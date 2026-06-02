"use client"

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
            ) : (
              <div className="flex flex-col gap-4">
                {/* Summary header */}
                <p className="border-b pb-1.5 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Lines · {data.lines.length}
                  <span className="ml-3 font-semibold text-foreground normal-case tracking-normal">
                    {data.total_value.toLocaleString("sv-SE", { minimumFractionDigits: 2 })} SEK
                  </span>
                  {data.backorder_count > 0 && (
                    <span className="ml-3 text-amber-600 normal-case tracking-normal">
                      {data.backorder_count} backorder{data.backorder_count !== 1 ? "s" : ""}
                    </span>
                  )}
                </p>
                {data.lines.length > 0 && (
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {data.lines.slice(0, 6).map((l) => (
                      <div key={l.id} className="flex items-center justify-between gap-3">
                        <span className="font-mono text-xs text-muted-foreground truncate">{l.nplpackid}</span>
                        <span className="flex shrink-0 items-center gap-2 text-xs">
                          <span className="tabular-nums">{l.quantity_delivered ?? l.quantity_ordered} pcs</span>
                          {l.total_price_sek && (
                            <span className="text-muted-foreground tabular-nums">
                              {parseFloat(l.total_price_sek).toLocaleString("sv-SE")} SEK
                            </span>
                          )}
                          {l.backorder && <span className="text-amber-600">backorder</span>}
                        </span>
                      </div>
                    ))}
                    {data.lines.length > 6 && (
                      <p className="text-xs text-muted-foreground col-span-full">+{data.lines.length - 6} more lines</p>
                    )}
                  </div>
                )}
                <Button
                  size="sm"
                  className="w-fit"
                  nativeButton={false}
                  render={<Link href={`/orders/${order.id}`} onClick={(e) => e.stopPropagation()} />}
                >
                  View order
                </Button>
              </div>
            )}
          </TableCell>
        </TableRow>
      )}
    </>
  )
}
