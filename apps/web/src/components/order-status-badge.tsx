// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import { Badge } from "@/components/ui/badge"
import type { OrderStatus } from "@/lib/api"

const STYLE: Record<OrderStatus, string> = {
  creating:   "bg-muted text-muted-foreground border-border",
  ordered:    "bg-blue-50 text-blue-700 border-blue-200",
  fulfilling: "bg-blue-50 text-blue-700 border-blue-200",
  shipped:    "bg-amber-50 text-amber-700 border-amber-200",
  in_route:   "bg-amber-50 text-amber-700 border-amber-200",
  received:   "bg-emerald-50 text-emerald-700 border-emerald-200",
  cancelled:  "bg-muted text-muted-foreground border-border line-through",
}

const LABEL: Record<OrderStatus, string> = {
  creating:   "Draft",
  ordered:    "Ordered",
  fulfilling: "Fulfilling",
  shipped:    "Shipped",
  in_route:   "In route",
  received:   "Received",
  cancelled:  "Cancelled",
}

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return (
    <Badge variant="outline" className={`text-xs ${STYLE[status]}`}>
      {LABEL[status]}
    </Badge>
  )
}
