// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"

import { CatalogFilters, type LiveFilter } from "@/components/catalog-filters"

export const metadata: Metadata = { title: "Medications" }
import { ResultsTable } from "@/components/results-table"
import { Button } from "@/components/ui/button"
import {
  listMedications,
  searchMedications,
  type Medication,
  type MedicationHit,
} from "@/lib/api"

const PAGE_SIZE = 20

function parseLive(raw: string | undefined): LiveFilter {
  if (raw === "inactive" || raw === "all") return raw
  return "active"
}

function liveParam(f: LiveFilter): boolean | undefined {
  if (f === "all") return undefined
  return f === "active"
}

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{
    q?: string; atc?: string; form?: string; route?: string
    live?: string; has_substance?: string; has_docs?: string; has_packages?: string; page?: string
  }>
}) {
  const { q, atc, form, route, live: liveRaw, has_substance, has_docs, has_packages, page: pageParam } = await searchParams
  const query        = q?.trim() ?? ""
  const isSearch     = query.length > 0
  const liveFilter   = parseLive(liveRaw)
  const hasSubstance = has_substance !== "false"
  const hasDocs      = has_docs !== "false"
  const hasPackages  = has_packages !== "false"
  const page         = Math.max(1, Number(pageParam) || 1)

  const hits: MedicationHit[] = isSearch
    ? await searchMedications(query, PAGE_SIZE, { form, route, hasSubstance, hasDocs, hasPackages })
    : []
  const result = isSearch ? null : await listMedications({
    atc, form, route,
    hasSubstance: hasSubstance || undefined,
    hasDocs: hasDocs || undefined,
    hasPackages: hasPackages || undefined,
    limit: PAGE_SIZE,
    offset: (page - 1) * PAGE_SIZE,
  })

  const rows: (Medication | MedicationHit)[] = isSearch ? hits : (result?.items ?? [])
  const totalPages = result ? Math.max(1, Math.ceil(result.total / PAGE_SIZE)) : 1
  const from = result && result.total > 0 ? (page - 1) * PAGE_SIZE + 1 : 0
  const to   = result ? (page - 1) * PAGE_SIZE + result.items.length : 0

  const pageHref = (p: number) => {
    const params = new URLSearchParams()
    if (atc) params.set("atc", atc)
    if (form) params.set("form", form)
    if (route) params.set("route", route)
    if (liveFilter !== "active") params.set("live", liveFilter)
    if (!hasSubstance) params.set("has_substance", "false")
    if (!hasDocs) params.set("has_docs", "false")
    if (!hasPackages) params.set("has_packages", "false")
    if (p > 1) params.set("page", String(p))
    const qs = params.toString()
    return qs ? `/?${qs}` : "/"
  }

  return (
    <div className="h-full flex flex-col">
      {/* Toolbar */}
      <div className="flex h-12 shrink-0 items-center justify-between gap-4 border-b px-4">
        <CatalogFilters
          q={q} form={form} route={route} liveFilter={liveFilter}
          hasSubstance={hasSubstance} hasDocs={hasDocs} hasPackages={hasPackages}
        />
        <div className="flex items-center gap-2 shrink-0">
          <span className="text-sm text-muted-foreground">
            {isSearch
              ? rows.length === 0 ? "No matches" : `${rows.length} results`
              : result!.total === 0 ? "0" : `${from}–${to} of ${result!.total.toLocaleString()}`}
          </span>
          {!isSearch && (
            <>
              {page > 1
                ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page - 1)} />}>Previous</Button>
                : <Button variant="outline" size="sm" disabled>Previous</Button>}
              <span className="text-sm text-muted-foreground tabular-nums">{page} / {totalPages}</span>
              {page < totalPages
                ? <Button variant="outline" size="sm" nativeButton={false} render={<Link href={pageHref(page + 1)} />}>Next</Button>
                : <Button variant="outline" size="sm" disabled>Next</Button>}
            </>
          )}
        </div>
      </div>

      {/* Table */}
      <ResultsTable rows={rows} withMatch={isSearch} live={liveParam(liveFilter)} />
    </div>
  )
}
