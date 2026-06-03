// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"

import { WardFilters } from "@/components/ward-filters"

export const metadata: Metadata = { title: "Wards" }
import { WardsTable } from "@/components/wards-table"
import { Button } from "@/components/ui/button"
import { listWards } from "@/lib/api"

const PAGE_SIZE = 20

export default async function WardsPage({
  searchParams,
}: {
  searchParams: Promise<{ region?: string; type?: string; page?: string }>
}) {
  const { region, type, page: pageParam } = await searchParams
  const page = Math.max(1, Number(pageParam) || 1)

  const result = await listWards({
    region: region || undefined,
    type: type || undefined,
    limit: PAGE_SIZE,
    offset: (page - 1) * PAGE_SIZE,
  })

  const totalPages = Math.max(1, Math.ceil(result.total / PAGE_SIZE))
  const from = result.total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const to   = (page - 1) * PAGE_SIZE + result.items.length

  const pageHref = (p: number) => {
    const params = new URLSearchParams()
    if (region) params.set("region", region)
    if (type) params.set("type", type)
    if (p > 1) params.set("page", String(p))
    const qs = params.toString()
    return qs ? `/wards?${qs}` : "/wards"
  }

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex h-12 shrink-0 items-center justify-between gap-4 border-b px-4">
        <WardFilters region={region} type={type} />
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
      <WardsTable wards={result.items} />
    </div>
  )
}
