// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import { RegionOrdersChart, WardTypeChart } from "@/components/analytics-charts"

export const metadata: Metadata = { title: "Analytics · Wards" }
import { AnalyticsTabs } from "@/components/analytics-tabs"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { getDashboard, getWardAnalytics } from "@/lib/api"

export default async function OverviewWardsPage() {
  const [stats, data] = await Promise.all([getDashboard(), getWardAnalytics()])

  return (
    <div className="h-full flex flex-col">
      <div className="flex h-12 shrink-0 items-center border-b px-4">
        <AnalyticsTabs active="wards" />
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        <div className="p-6 flex flex-col gap-6">

          <div className="grid gap-4 grid-cols-2 sm:grid-cols-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total wards</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{stats.total_wards.toLocaleString("sv-SE")}</div>
                <p className="text-xs text-muted-foreground">care units tracked</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Below par</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums text-amber-600">{stats.below_par_items.toLocaleString("sv-SE")}</div>
                <p className="text-xs text-muted-foreground">stock items need restocking</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total types</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{data.by_type.length}</div>
                <p className="text-xs text-muted-foreground">ward categories</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Active regions</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold tabular-nums">{data.by_region_orders.length}</div>
                <p className="text-xs text-muted-foreground">regions with orders</p>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-7">
            <Card className="lg:col-span-4">
              <CardHeader>
                <CardTitle className="text-sm font-medium">Orders by ward type</CardTitle>
                <CardDescription>Total orders per care unit category</CardDescription>
              </CardHeader>
              <CardContent>
                <WardTypeChart data={data.by_type} />
              </CardContent>
            </Card>
            <Card className="lg:col-span-3">
              <CardHeader>
                <CardTitle className="text-sm font-medium">Orders by region</CardTitle>
                <CardDescription>Top 5 regions by order volume</CardDescription>
              </CardHeader>
              <CardContent>
                <RegionOrdersChart data={data.by_region_orders} />
              </CardContent>
            </Card>
          </div>

        </div>
      </div>
    </div>
  )
}
