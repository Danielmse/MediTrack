"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { useRouter } from "next/navigation"

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectSeparator,
  SelectValue,
} from "@/components/ui/select"

const REGIONS = [
  "Stockholm", "Västra Götaland", "Skåne", "Uppsala", "Östergötland",
  "Dalarna", "Norrbotten", "Västernorrland", "Jönköping", "Örebro",
  "Halland", "Gävleborg",
]

const TYPES = [
  { value: "avdelning",   label: "Avdelning" },
  { value: "mottagning",  label: "Mottagning" },
  { value: "iva",         label: "IVA" },
  { value: "vardcentral", label: "Vårdcentral" },
  { value: "aldreboende", label: "Äldreboende" },
  { value: "akuten",      label: "Akuten" },
]

type Props = { region?: string; type?: string }

export function WardFilters({ region, type }: Props) {
  const router = useRouter()

  function nav(patch: { region?: string; type?: string }) {
    const p = new URLSearchParams()
    const r = "region" in patch ? patch.region : region
    const t = "type"   in patch ? patch.type   : type
    if (r) p.set("region", r)
    if (t) p.set("type", t)
    const qs = p.toString()
    router.push(qs ? `/wards?${qs}` : "/wards")
  }

  return (
    <div className="flex items-center gap-2">
      <Select value={region ?? ""} onValueChange={(v) => nav({ region: v || undefined })}>
        <SelectTrigger className="w-44">
          <span className={`flex-1 text-left text-sm${!region ? " text-muted-foreground" : ""}`}>
            {region || "All regions"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All regions</SelectItem>
          <SelectSeparator />
          {REGIONS.map((r) => <SelectItem key={r} value={r}>{r}</SelectItem>)}
        </SelectContent>
      </Select>

      <Select value={type ?? ""} onValueChange={(v) => nav({ type: v || undefined })}>
        <SelectTrigger className="w-36">
          <span className={`flex-1 text-left text-sm${!type ? " text-muted-foreground" : ""}`}>
            {type ? (TYPES.find(t => t.value === type)?.label ?? type) : "All types"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All types</SelectItem>
          <SelectSeparator />
          {TYPES.map((t) => <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  )
}
