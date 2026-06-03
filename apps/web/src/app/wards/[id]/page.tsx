// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"

import { OrderStatusBadge } from "@/components/order-status-badge"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { getWard, getWardOrders, getWardStock } from "@/lib/api"

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params
  const ward = await getWard(Number(id))
  return { title: ward.name }
}

export default async function WardPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>
  searchParams: Promise<{ tab?: string; page?: string }>
}) {
  const { id } = await params
  const { tab = "stock", page: pageParam } = await searchParams
  const wardId = Number(id)
  const page = Math.max(1, Number(pageParam) || 1)
  const PAGE_SIZE = 20

  const [ward, stock, orders] = await Promise.all([
    getWard(wardId),
    tab === "stock" ? getWardStock(wardId) : Promise.resolve([]),
    tab === "orders" ? getWardOrders(wardId, { limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE }) : Promise.resolve(null),
  ])

  const tabHref = (t: string) => `/wards/${id}?tab=${t}`
  const pageHref = (p: number) => `/wards/${id}?tab=orders${p > 1 ? `&page=${p}` : ""}`
  const totalPages = orders ? Math.max(1, Math.ceil(orders.total / PAGE_SIZE)) : 1
  const belowPar = stock.filter(s => s.par_level != null && s.quantity_on_hand < s.par_level!)

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex h-12 shrink-0 items-center justify-between gap-4 border-b px-4">
        <div className="flex items-center gap-2 text-sm">
          <Link href="/wards" className="text-muted-foreground hover:underline">Wards</Link>
          <span className="text-muted-foreground">/</span>
          <span className="font-medium">{ward.name}</span>
          <span className="text-muted-foreground">·</span>
          <span className="text-muted-foreground capitalize">{ward.type}</span>
          {ward.specialty && <><span className="text-muted-foreground">·</span><span className="text-muted-foreground">{ward.specialty}</span></>}
          {ward.bed_count && <><span className="text-muted-foreground">·</span><span className="text-muted-foreground tabular-nums">{ward.bed_count} beds</span></>}
        </div>
        <div className="flex items-center gap-3">
          {belowPar.length > 0 && tab === "stock" && (
            <span className="text-xs font-medium text-amber-600">{belowPar.length} below par</span>
          )}
          {/* Tabs */}
          <div className="flex">
            {["stock", "orders"].map((t) => (
              <Link
                key={t}
                href={tabHref(t)}
                className={`px-3 py-1 text-sm font-medium capitalize transition-colors ${
                  tab === t ? "text-foreground" : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {t}
              </Link>
            ))}
          </div>
          {tab === "orders" && orders && (
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">{orders.total.toLocaleString()}</span>
              {page > 1
                ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page - 1)} />}>Previous</Button>
                : <Button variant="outline" size="sm" disabled>Previous</Button>}
              <span className="text-sm text-muted-foreground tabular-nums">{page} / {totalPages}</span>
              {page < totalPages
                ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page + 1)} />}>Next</Button>
                : <Button variant="outline" size="sm" disabled>Next</Button>}
            </div>
          )}
        </div>
      </div>

      {/* Stock tab */}
      {tab === "stock" && (
        <div className="flex-1 overflow-y-auto min-h-0">
          <Table>
            <TableHeader className="sticky top-0 z-10 bg-background">
              <TableRow className="hover:bg-transparent">
                <TableHead>Product</TableHead>
                <TableHead className="w-[100px] text-right">On hand</TableHead>
                <TableHead className="w-[100px] text-right">Par level</TableHead>
                <TableHead className="w-[100px] text-right">Max level</TableHead>
                <TableHead className="w-[120px]">Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {stock.map((s) => {
                const low = s.par_level != null && s.quantity_on_hand < s.par_level
                return (
                  <TableRow key={s.nplpackid} className={low ? "bg-amber-50/50" : undefined}>
                    <TableCell>
                      {s.medication_name
                        ? <span className="text-sm font-medium">{s.medication_name}</span>
                        : null}
                      {s.pack_text
                        ? <span className="ml-1.5 text-xs text-muted-foreground">{s.pack_text}</span>
                        : null}
                      <span className="ml-1.5 font-mono text-xs text-muted-foreground">{s.nplpackid}</span>
                    </TableCell>
                    <TableCell className={`text-right tabular-nums font-medium ${low ? "text-amber-600" : ""}`}>
                      {s.quantity_on_hand}
                    </TableCell>
                    <TableCell className="text-muted-foreground text-right tabular-nums">{s.par_level ?? "—"}</TableCell>
                    <TableCell className="text-muted-foreground text-right tabular-nums">{s.max_level ?? "—"}</TableCell>
                    <TableCell>
                      <Badge variant="outline" className={low
                        ? "text-xs bg-amber-50 text-amber-700 border-amber-200"
                        : "text-xs bg-emerald-50 text-emerald-700 border-emerald-200"}>
                        {low ? "Below par" : "OK"}
                      </Badge>
                    </TableCell>
                  </TableRow>
                )
              })}
              {stock.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className="h-32 text-center text-muted-foreground">No stock cards.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}

      {/* Orders tab */}
      {tab === "orders" && orders && (
        <div className="flex-1 overflow-y-auto min-h-0">
          <Table>
            <TableHeader className="sticky top-0 z-10 bg-background">
              <TableRow className="hover:bg-transparent">
                <TableHead>Reference</TableHead>
                <TableHead className="w-[110px]">Status</TableHead>
                <TableHead className="w-[100px]">Created</TableHead>
                <TableHead className="w-[100px]">Expected</TableHead>
                <TableHead className="w-[72px]">On time</TableHead>
                <TableHead>Mode</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {orders.items.map((o) => (
                <TableRow key={o.id}>
                  <TableCell className="font-mono text-sm tabular-nums">
                    <Link href={`/orders/${o.id}`} className="hover:underline">{o.reference_no}</Link>
                  </TableCell>
                  <TableCell><OrderStatusBadge status={o.status} /></TableCell>
                  <TableCell className="text-muted-foreground text-sm tabular-nums">
                    {new Date(o.created_at).toLocaleDateString("sv-SE")}
                  </TableCell>
                  <TableCell className="text-muted-foreground text-sm tabular-nums">
                    {o.expected_delivery_date ?? "—"}
                  </TableCell>
                  <TableCell>
                    {o.on_time == null ? <span className="text-muted-foreground">—</span>
                      : o.on_time
                      ? <span className="text-xs text-emerald-600">Yes</span>
                      : <span className="text-xs text-red-500">Late</span>}
                  </TableCell>
                  <TableCell className="text-muted-foreground text-sm">{o.shipment_mode ?? "—"}</TableCell>
                </TableRow>
              ))}
              {orders.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6} className="h-32 text-center text-muted-foreground">No orders.</TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}
