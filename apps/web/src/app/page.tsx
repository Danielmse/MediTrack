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
import { listMedications } from "@/lib/api"

const PAGE_SIZE = 25

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; atc?: string; page?: string }>
}) {
  const { q, atc, page: pageParam } = await searchParams
  const page = Math.max(1, Number(pageParam) || 1)
  const result = await listMedications({
    q,
    atc,
    limit: PAGE_SIZE,
    offset: (page - 1) * PAGE_SIZE,
  })

  const totalPages = Math.max(1, Math.ceil(result.total / PAGE_SIZE))
  const from = result.total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const to = (page - 1) * PAGE_SIZE + result.items.length

  // Build a page link that carries the current filter; page 1 stays clean (`/`).
  const pageHref = (p: number) => {
    const params = new URLSearchParams()
    if (q) params.set("q", q)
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
          placeholder="Search by name…"
          className="sm:max-w-xs"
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
            </TableRow>
          </TableHeader>
          <TableBody>
            {result.items.map((m) => (
              <TableRow key={m.nplid}>
                <TableCell className="font-medium">{m.name}</TableCell>
                <TableCell className="text-muted-foreground tabular-nums">
                  {m.atc}
                </TableCell>
                <TableCell>{m.form_name}</TableCell>
                <TableCell>{m.strength ?? "—"}</TableCell>
                <TableCell>{m.route ?? "—"}</TableCell>
              </TableRow>
            ))}
            {result.items.length === 0 && (
              <TableRow>
                <TableCell
                  colSpan={5}
                  className="text-muted-foreground h-24 text-center"
                >
                  No medications match.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      <div className="flex flex-col items-center justify-between gap-3 sm:flex-row">
        <p className="text-muted-foreground text-sm">
          {result.total === 0
            ? "0 medications"
            : `${from.toLocaleString()}–${to.toLocaleString()} of ${result.total.toLocaleString()}`}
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
    </div>
  )
}
