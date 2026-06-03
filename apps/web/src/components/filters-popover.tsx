"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { useRouter } from "next/navigation"
import { SlidersHorizontalIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import type { LiveFilter } from "./catalog-filters"

type Props = {
  form?: string
  route?: string
  liveFilter: LiveFilter
  hasSubstance: boolean
  hasDocs: boolean
  hasPackages: boolean
}

export function FiltersPopover({
  form,
  route,
  liveFilter,
  hasSubstance,
  hasDocs,
  hasPackages,
}: Props) {
  const router = useRouter()

  // Badge counts filters that deviate from defaults (active=on, substance=on, docs=on).
  const activeCount = [
    liveFilter !== "active",
    !hasSubstance,
    !hasDocs,
    !hasPackages,
  ].filter(Boolean).length

  function buildHref(patch: Partial<{
    liveFilter: LiveFilter
    hasSubstance: boolean
    hasDocs: boolean
    hasPackages: boolean
  }>) {
    const lv = "liveFilter"   in patch ? patch.liveFilter  : liveFilter
    const hs = "hasSubstance" in patch ? patch.hasSubstance : hasSubstance
    const hd = "hasDocs"      in patch ? patch.hasDocs     : hasDocs
    const hp = "hasPackages"  in patch ? patch.hasPackages  : hasPackages
    const next: Record<string, string> = {}
    if (form) next.form = form
    if (route) next.route = route
    if (lv !== "active") next.live = lv!
    if (!hs) next.has_substance = "false"
    if (!hd) next.has_docs = "false"
    if (!hp) next.has_packages = "false"
    const qs = new URLSearchParams(next).toString()
    return qs ? `/?${qs}` : "/"
  }

  const showActive   = liveFilter === "active"   || liveFilter === "all"
  const showInactive = liveFilter === "inactive" || liveFilter === "all"

  function toggleStatus(which: "active" | "inactive") {
    let next: LiveFilter
    if (which === "active") {
      const a = !showActive
      next = a && showInactive ? "all" : a ? "active" : showInactive ? "inactive" : "all"
    } else {
      const i = !showInactive
      next = showActive && i ? "all" : showActive ? "active" : i ? "inactive" : "all"
    }
    router.push(buildHref({ liveFilter: next }))
  }

  return (
    <Popover>
      <PopoverTrigger
        render={
          <Button variant="outline" size="sm" className="gap-2">
            <SlidersHorizontalIcon className="size-4" />
            Filters
            {activeCount > 0 && (
              <span className="bg-primary text-primary-foreground flex size-4 items-center justify-center rounded-full text-xs">
                {activeCount}
              </span>
            )}
          </Button>
        }
      />

      <PopoverContent align="start" className="w-56 p-3">
        <div className="flex flex-col gap-4">

          {/* Status */}
          <div className="flex flex-col gap-2">
            <p className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Status
            </p>
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={showActive}
                onCheckedChange={() => toggleStatus("active")}
              />
              Aktiva (orderbara)
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={showInactive}
                onCheckedChange={() => toggleStatus("inactive")}
              />
              Inaktiva (avregistrerade)
            </label>
          </div>

          {/* Data presence */}
          <div className="flex flex-col gap-2">
            <p className="text-muted-foreground text-xs font-medium tracking-wide uppercase">
              Data
            </p>
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={hasSubstance}
                onCheckedChange={(v) =>
                  router.push(buildHref({ hasSubstance: v === true }))
                }
              />
              Har substans
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={hasDocs}
                onCheckedChange={(v) =>
                  router.push(buildHref({ hasDocs: v === true }))
                }
              />
              Har produktresumé
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-sm">
              <Checkbox
                checked={hasPackages}
                onCheckedChange={(v) =>
                  router.push(buildHref({ hasPackages: v === true }))
                }
              />
              Har orderbara förpackningar
            </label>
          </div>

          {activeCount > 0 && (
            <Button
              variant="ghost"
              size="sm"
              className="text-muted-foreground w-full"
              onClick={() => router.push(buildHref({
                liveFilter: "active",
                hasSubstance: true,
                hasDocs: true,
                hasPackages: true,
              }))}
            >
              Rensa filter
            </Button>
          )}
        </div>
      </PopoverContent>
    </Popover>
  )
}
