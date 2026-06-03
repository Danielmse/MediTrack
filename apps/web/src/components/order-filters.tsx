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
import type { OrderStatus, Supplier } from "@/lib/api"

const STATUSES: { value: OrderStatus; label: string }[] = [
  { value: "creating",   label: "Draft" },
  { value: "ordered",    label: "Ordered" },
  { value: "fulfilling", label: "Fulfilling" },
  { value: "shipped",    label: "Shipped" },
  { value: "in_route",   label: "In route" },
  { value: "received",   label: "Received" },
  { value: "cancelled",  label: "Cancelled" },
]

type Props = { status?: string; supplier_id?: string; suppliers: Supplier[] }

export function OrderFilters({ status, supplier_id, suppliers }: Props) {
  const router = useRouter()

  function nav(patch: { status?: string; supplier_id?: string }) {
    const p = new URLSearchParams()
    const s  = "status"      in patch ? patch.status      : status
    const si = "supplier_id" in patch ? patch.supplier_id : supplier_id
    if (s)  p.set("status", s)
    if (si) p.set("supplier_id", si)
    const qs = p.toString()
    router.push(qs ? `/orders?${qs}` : "/orders")
  }

  return (
    <div className="flex items-center gap-2">
      <Select value={status ?? ""} onValueChange={(v) => nav({ status: v || undefined })}>
        <SelectTrigger className="w-36">
          <span className={`flex-1 text-left text-sm${!status ? " text-muted-foreground" : ""}`}>
            {status ? (STATUSES.find(s => s.value === status)?.label ?? status) : "All statuses"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All statuses</SelectItem>
          <SelectSeparator />
          {STATUSES.map((s) => <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>)}
        </SelectContent>
      </Select>

      <Select value={supplier_id ?? ""} onValueChange={(v) => nav({ supplier_id: v || undefined })}>
        <SelectTrigger className="w-52">
          <span className={`flex-1 text-left text-sm truncate${!supplier_id ? " text-muted-foreground" : ""}`}>
            {supplier_id ? (suppliers.find(s => String(s.id) === supplier_id)?.name ?? supplier_id) : "All suppliers"}
          </span>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="">All suppliers</SelectItem>
          <SelectSeparator />
          {suppliers.map((s) => <SelectItem key={s.id} value={String(s.id)}>{s.name}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  )
}
