// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"

import { OrderStatusBadge } from "@/components/order-status-badge"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { getOrder } from "@/lib/api"

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params
  const order = await getOrder(Number(id))
  return { title: order.reference_no }
}

export default async function OrderPage({
  params,
}: {
  params: Promise<{ id: string }>
}) {
  const { id } = await params
  const order = await getOrder(Number(id))

  const fmt = (s: string | null) =>
    s ? new Date(s).toLocaleString("sv-SE", { dateStyle: "short", timeStyle: "short" }) : "—"

  const totalValue = order.lines.reduce((sum, l) => {
    return sum + (l.total_price_sek ? parseFloat(l.total_price_sek) : 0)
  }, 0)

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex h-12 shrink-0 items-center justify-between gap-4 border-b px-4">
        <div className="flex items-center gap-2 text-sm">
          <Link href="/orders" className="text-muted-foreground hover:underline">Orders</Link>
          <span className="text-muted-foreground">/</span>
          <span className="font-medium tabular-nums">{order.reference_no}</span>
          <OrderStatusBadge status={order.status} />
        </div>
        <div className="flex items-center gap-4">
          {order.on_time != null && (
            <span className={`text-xs font-medium ${order.on_time ? "text-emerald-600" : "text-red-500"}`}>
              {order.on_time ? "On time" : "Late delivery"}
            </span>
          )}
          <p className="text-sm text-muted-foreground tabular-nums">
            {order.lines.length} lines · {totalValue.toLocaleString("sv-SE", { minimumFractionDigits: 2 })} SEK
          </p>
        </div>
      </div>

      {/* Lifecycle timeline */}
      <div className="shrink-0 grid grid-cols-2 gap-3 border-b px-4 py-3 text-sm sm:grid-cols-3 md:grid-cols-5">
        {[
          { label: "Created",   value: fmt(order.created_at) },
          { label: "Submitted", value: fmt(order.submitted_at) },
          { label: "Confirmed", value: fmt(order.confirmed_at) },
          { label: "Shipped",   value: fmt(order.shipped_at) },
          { label: "Delivered", value: fmt(order.delivered_at) },
        ].map(({ label, value }) => (
          <div key={label}>
            <p className="text-xs text-muted-foreground">{label}</p>
            <p className="tabular-nums">{value}</p>
          </div>
        ))}
      </div>

      {/* Line items */}
      <div className="flex-1 overflow-y-auto min-h-0">
        <Table>
          <TableHeader className="sticky top-0 z-10 bg-background">
            <TableRow className="hover:bg-transparent">
              <TableHead>Product</TableHead>
              <TableHead className="w-[80px] text-right">Ordered</TableHead>
              <TableHead className="w-[80px] text-right">Shipped</TableHead>
              <TableHead className="w-[80px] text-right">Delivered</TableHead>
              <TableHead className="w-[120px] text-right">Unit price</TableHead>
              <TableHead className="w-[120px] text-right">Total</TableHead>
              <TableHead className="w-[90px]">Backorder</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {order.lines.map((l) => (
              <TableRow key={l.id} className={l.backorder ? "bg-amber-50/50" : ""}>
                <TableCell>
                  {l.medication_name
                    ? <span className="text-sm font-medium">{l.medication_name}</span>
                    : null}
                  {l.pack_text
                    ? <span className="ml-1.5 text-xs text-muted-foreground">{l.pack_text}</span>
                    : null}
                  {!l.medication_name && !l.pack_text
                    ? <span className="font-mono text-xs text-muted-foreground">{l.nplpackid}</span>
                    : null}
                </TableCell>
                <TableCell className="text-right tabular-nums">{l.quantity_ordered}</TableCell>
                <TableCell className="text-right tabular-nums text-muted-foreground">{l.quantity_shipped ?? "—"}</TableCell>
                <TableCell className="text-right tabular-nums text-muted-foreground">{l.quantity_delivered ?? "—"}</TableCell>
                <TableCell className="text-right tabular-nums text-muted-foreground">
                  {parseFloat(l.unit_price_sek).toLocaleString("sv-SE", { minimumFractionDigits: 2 })}
                </TableCell>
                <TableCell className="text-right tabular-nums font-medium">
                  {l.total_price_sek
                    ? parseFloat(l.total_price_sek).toLocaleString("sv-SE", { minimumFractionDigits: 2 })
                    : "—"}
                </TableCell>
                <TableCell>
                  {l.backorder && <span className="text-xs text-amber-600">Backorder</span>}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}
