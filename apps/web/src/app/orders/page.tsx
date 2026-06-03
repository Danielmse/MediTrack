// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"

import { OrderFilters } from "@/components/order-filters"

export const metadata: Metadata = { title: "Orders" }
import { OrdersTable } from "@/components/orders-table"
import { Button } from "@/components/ui/button"
import { listOrders, listSuppliers } from "@/lib/api"

const PAGE_SIZE = 20

export default async function OrdersPage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string; supplier_id?: string; page?: string }>
}) {
  const { status, supplier_id, page: pageParam } = await searchParams
  const page = Math.max(1, Number(pageParam) || 1)

  const [result, suppliers] = await Promise.all([
    listOrders({
      status: status || undefined,
      supplier_id: supplier_id ? Number(supplier_id) : undefined,
      limit: PAGE_SIZE,
      offset: (page - 1) * PAGE_SIZE,
    }),
    listSuppliers(),
  ])

  const totalPages = Math.max(1, Math.ceil(result.total / PAGE_SIZE))
  const from = result.total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const to   = (page - 1) * PAGE_SIZE + result.items.length

  const pageHref = (p: number) => {
    const params = new URLSearchParams()
    if (status) params.set("status", status)
    if (supplier_id) params.set("supplier_id", supplier_id)
    if (p > 1) params.set("page", String(p))
    const qs = params.toString()
    return qs ? `/orders?${qs}` : "/orders"
  }

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex h-12 shrink-0 items-center justify-between gap-4 border-b px-4">
        <OrderFilters status={status} supplier_id={supplier_id} suppliers={suppliers} />
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-sm text-muted-foreground">
            {result.total === 0 ? "0" : `${from}–${to} of ${result.total.toLocaleString()}`}
          </span>
          {page > 1
            ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page - 1)} />}>Previous</Button>
            : <Button variant="outline" size="sm" disabled>Previous</Button>}
          <span className="text-sm text-muted-foreground tabular-nums">{page} / {totalPages}</span>
          {page < totalPages
            ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page + 1)} />}>Next</Button>
            : <Button variant="outline" size="sm" disabled>Next</Button>}
        </div>
      </div>

      {/* Table */}
      <OrdersTable orders={result.items} />
    </div>
  )
}
