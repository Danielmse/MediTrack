import Link from "next/link"
import { SearchIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  listMedications,
  searchMedications,
  type Medication,
  type MedicationHit,
} from "@/lib/api"

const PAGE_SIZE = 25

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; atc?: string; page?: string }>
}) {
  const { q, atc, page: pageParam } = await searchParams
  const query = q?.trim() ?? ""
  const isSearch = query.length > 0
  const page = Math.max(1, Number(pageParam) || 1)

  // A query runs semantic search over the embeddings; otherwise we browse the catalog
  // (filterable by ATC, paginated). The two modes use different endpoints.
  const hits: MedicationHit[] = isSearch ? await searchMedications(query, PAGE_SIZE) : []
  const result = isSearch
    ? null
    : await listMedications({ atc, limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE })

  const rows: (Medication | MedicationHit)[] = isSearch ? hits : (result?.items ?? [])
  const totalPages = result ? Math.max(1, Math.ceil(result.total / PAGE_SIZE)) : 1
  const from = result && result.total > 0 ? (page - 1) * PAGE_SIZE + 1 : 0
  const to = result ? (page - 1) * PAGE_SIZE + result.items.length : 0

  // Browse pagination carries the ATC filter; the query lives only in search mode.
  const pageHref = (p: number) => {
    const params = new URLSearchParams()
    if (atc) params.set("atc", atc)
    if (p > 1) params.set("page", String(p))
    const qs = params.toString()
    return qs ? `/?${qs}` : "/"
  }

  return (
    <div className="flex flex-1 flex-col gap-4 p-4 md:p-6">
      <form className="flex flex-col gap-2 sm:flex-row">
        <Input
          key={`q-${q ?? ""}`}
          name="q"
          defaultValue={q ?? ""}
          placeholder="Search by name or what it treats…"
          className="sm:max-w-sm"
        />
        <Input
          key={`atc-${atc ?? ""}`}
          name="atc"
          defaultValue={atc ?? ""}
          placeholder="ATC prefix, e.g. N02"
          className="sm:max-w-[12rem]"
        />
        <Button type="submit">
          <SearchIcon />
          Search
        </Button>
      </form>

      <div className="overflow-hidden rounded-lg border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>ATC</TableHead>
              <TableHead>Form</TableHead>
              <TableHead>Strength</TableHead>
              <TableHead>Route</TableHead>
              {isSearch && <TableHead className="text-right">Match</TableHead>}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((m) => (
              <TableRow key={m.nplid}>
                <TableCell className="font-medium">{m.name}</TableCell>
                <TableCell className="text-muted-foreground tabular-nums">
                  {m.atc}
                </TableCell>
                <TableCell>{m.form_name}</TableCell>
                <TableCell>{m.strength ?? "—"}</TableCell>
                <TableCell>{m.route ?? "—"}</TableCell>
                {isSearch && (
                  <TableCell className="text-muted-foreground text-right tabular-nums">
                    {Math.round((m as MedicationHit).score * 100)}%
                  </TableCell>
                )}
              </TableRow>
            ))}
            {rows.length === 0 && (
              <TableRow>
                <TableCell
                  colSpan={isSearch ? 6 : 5}
                  className="text-muted-foreground h-24 text-center"
                >
                  No medications match.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {isSearch ? (
        <p className="text-muted-foreground text-sm">
          {rows.length === 0
            ? `No semantic matches for “${query}”`
            : `Top ${rows.length} semantic ${rows.length === 1 ? "match" : "matches"} for “${query}”, ranked by relevance`}
        </p>
      ) : (
        <div className="flex flex-col items-center justify-between gap-3 sm:flex-row">
          <p className="text-muted-foreground text-sm">
            {result!.total === 0
              ? "0 medications"
              : `${from.toLocaleString()}–${to.toLocaleString()} of ${result!.total.toLocaleString()}`}
          </p>
          <div className="flex items-center gap-2">
            {page > 1 ? (
              <Button
                variant="outline"
                size="sm"
                nativeButton={false}
                render={<Link href={pageHref(page - 1)} />}
              >
                Previous
              </Button>
            ) : (
              <Button variant="outline" size="sm" disabled>
                Previous
              </Button>
            )}
            <span className="text-muted-foreground text-sm tabular-nums">
              Page {page.toLocaleString()} of {totalPages.toLocaleString()}
            </span>
            {page < totalPages ? (
              <Button
                variant="outline"
                size="sm"
                nativeButton={false}
                render={<Link href={pageHref(page + 1)} />}
              >
                Next
              </Button>
            ) : (
              <Button variant="outline" size="sm" disabled>
                Next
              </Button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
