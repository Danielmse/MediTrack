"use client"

import { useRouter } from "next/navigation"
import { SearchIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectSeparator,
  SelectValue,
} from "@/components/ui/select"
import { ALL_FORMS, ALL_ROUTES } from "@/lib/forms"
import { FiltersPopover } from "./filters-popover"

export type LiveFilter = "active" | "inactive" | "all"

type Props = {
  q?: string
  form?: string
  route?: string
  liveFilter: LiveFilter
  hasSubstance: boolean
  hasDocs: boolean
  hasPackages: boolean
}

export function CatalogFilters({
  q,
  form,
  route,
  liveFilter,
  hasSubstance,
  hasDocs,
  hasPackages,
}: Props) {
  const router = useRouter()

  function buildHref(patch: { form?: string; route?: string }) {
    const next: Record<string, string> = {}
    if (q) next.q = q
    const f = "form"  in patch ? patch.form  : form
    const r = "route" in patch ? patch.route : route
    if (f) next.form = f
    if (r) next.route = r
    if (liveFilter !== "active") next.live = liveFilter
    if (!hasSubstance) next.has_substance = "false"
    if (!hasDocs) next.has_docs = "false"
    if (!hasPackages) next.has_packages = "false"
    const qs = new URLSearchParams(next).toString()
    return qs ? `/?${qs}` : "/"
  }

  return (
    <div className="flex items-center gap-2">
      {/* Search — hidden inputs carry current filter state */}
      <form className="flex items-center gap-2 flex-1 max-w-sm" action="/" method="get">
        {form && <input type="hidden" name="form" value={form} />}
        {route && <input type="hidden" name="route" value={route} />}
        {liveFilter !== "active" && <input type="hidden" name="live" value={liveFilter} />}
        {!hasSubstance && <input type="hidden" name="has_substance" value="false" />}
        {!hasDocs && <input type="hidden" name="has_docs" value="false" />}
        {!hasPackages && <input type="hidden" name="has_packages" value="false" />}
        <div className="relative flex-1">
          <SearchIcon className="text-muted-foreground absolute top-1/2 left-3 size-4 -translate-y-1/2" />
          <Input
            key={`q-${q ?? ""}`}
            name="q"
            defaultValue={q ?? ""}
            placeholder="Search by name or what it treats…"
            className="pl-9"
          />
        </div>
        <Button type="submit">Search</Button>
      </form>

      {/* Form */}
      <Select
        value={form ?? ""}
        onValueChange={(val) => router.push(buildHref({ form: val || undefined }))}
      >
        <SelectTrigger className="w-44">
          <span className={`flex-1 text-left text-sm truncate${!form ? " text-muted-foreground" : ""}`}>
            {form ? (ALL_FORMS.find(f => f.code === form)?.label ?? form) : "All forms"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All forms</SelectItem>
              <SelectSeparator />
          {ALL_FORMS.map((f) => (
            <SelectItem key={f.code} value={f.code}>{f.label}</SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* Route — truncated labels to keep the dropdown clean */}
      <Select
        value={route ?? ""}
        onValueChange={(val) => router.push(buildHref({ route: val || undefined }))}
      >
        <SelectTrigger className="w-44">
          <span className={`flex-1 text-left text-sm truncate${!route ? " text-muted-foreground" : ""}`}>
            {route ? route.replace(" användning", "").replace("Användning ", "").replace("Administreringsväg ej relevant", "N/A") : "All routes"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All routes</SelectItem>
              <SelectSeparator />
          {ALL_ROUTES.map((r) => (
            <SelectItem key={r} value={r}>
              {r.replace(" användning", "").replace("Användning ", "").replace("Administreringsväg ej relevant", "N/A")}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* More filters */}
      <FiltersPopover
        form={form}
        route={route}
        liveFilter={liveFilter}
        hasSubstance={hasSubstance}
        hasDocs={hasDocs}
        hasPackages={hasPackages}
      />
    </div>
  )
}
