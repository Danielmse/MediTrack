// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import { OrderVolumeChart } from "@/components/analytics-charts"

export const metadata: Metadata = { title: "Analytics · Orders" }
import { AnalyticsTabs } from "@/components/analytics-tabs"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { getOrderAnalytics } from "@/lib/api"

export default async function OverviewOrdersPage() {
  const data = await getOrderAnalytics()

  const total   = data.by_month.reduce((s, d) => s + d.count, 0)
  const timed   = data.by_month.reduce((s, d) => s + d.with_timing, 0)
  const onTime  = data.by_month.reduce((s, d) => s + d.on_time, 0)
  const avgRate = timed > 0 ? Math.round((onTime / timed) * 100) : null

  return (
    <div className="h-full flex flex-col">
      <div className="flex h-12 shrink-0 items-center border-b px-4">
        <AnalyticsTabs active="orders" />
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        <div className="p-6 flex flex-col gap-6">

          <div className="grid gap-4 grid-cols-2 sm:grid-cols-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total orders</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{total.toLocaleString("sv-SE")}</div>
                <p className="text-xs text-muted-foreground">all years</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">On-time rate</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{avgRate != null ? `${avgRate}%` : "—"}</div>
                <p className="text-xs text-muted-foreground">{timed.toLocaleString("sv-SE")} delivered</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Avg / month</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">
                  {data.by_month.length > 0 ? Math.round(total / data.by_month.length).toLocaleString("sv-SE") : "—"}
                </div>
                <p className="text-xs text-muted-foreground">orders placed</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Suppliers</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{data.by_supplier.length}</div>
                <p className="text-xs text-muted-foreground">active</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-medium">Order volume</CardTitle>
              <CardDescription>Monthly order count · 3 years</CardDescription>
            </CardHeader>
            <CardContent>
              <OrderVolumeChart data={data.by_month} />
            </CardContent>
          </Card>

        </div>
      </div>
    </div>
  )
}
