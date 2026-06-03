"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  XAxis,
  YAxis,
} from "recharts"

import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import type { OrderAnalytics, WardAnalytics } from "@/lib/api"

// ── shared ────────────────────────────────────────────────────────────────────

function fmtMonth(m: string) {
  return new Date(m + "-01").toLocaleDateString("en-US", { month: "short", year: "2-digit" })
}

const WARD_LABELS: Record<string, string> = {
  avdelning: "Avdelning", mottagning: "Mottagning", iva: "IVA",
  vardcentral: "Vårdcentral", aldreboende: "Äldreboende", akuten: "Akuten",
}

// ── Order analytics ───────────────────────────────────────────────────────────

const volumeConfig: ChartConfig = {
  count: { label: "Orders", color: "hsl(var(--chart-1))" },
}

export function OrderVolumeChart({ data }: { data: OrderAnalytics["by_month"] }) {
  const chartData = data.map((d) => ({ month: fmtMonth(d.month), count: d.count }))
  return (
    <ChartContainer config={volumeConfig} className="h-[220px] w-full">
      <AreaChart data={chartData} margin={{ left: 0, right: 4, top: 4, bottom: 4 }}>
        <defs>
          <linearGradient id="fillOrderCount" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%"  stopColor="var(--color-count)" stopOpacity={0.25} />
            <stop offset="95%" stopColor="var(--color-count)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} interval={5} />
        <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11 }} width={36} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Area dataKey="count" stroke="var(--color-count)" fill="url(#fillOrderCount)" strokeWidth={2} dot={false} />
      </AreaChart>
    </ChartContainer>
  )
}


// ── Ward analytics ────────────────────────────────────────────────────────────

const wardVolumeConfig: ChartConfig = {
  count: { label: "Orders", color: "hsl(var(--chart-1))" },
}
const typeConfig: ChartConfig = {
  order_count: { label: "Orders", color: "hsl(var(--chart-4))" },
}
export function WardVolumeChart({ data }: { data: WardAnalytics["by_month"] }) {
  const chartData = data.map((d) => ({ month: fmtMonth(d.month), count: d.count }))
  return (
    <ChartContainer config={wardVolumeConfig} className="h-[220px] w-full">
      <AreaChart data={chartData} margin={{ left: 0, right: 4, top: 4, bottom: 4 }}>
        <defs>
          <linearGradient id="fillWardCount" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%"  stopColor="var(--color-count)" stopOpacity={0.25} />
            <stop offset="95%" stopColor="var(--color-count)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} interval={5} />
        <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11 }} width={36} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Area dataKey="count" stroke="var(--color-count)" fill="url(#fillWardCount)" strokeWidth={2} dot={false} />
      </AreaChart>
    </ChartContainer>
  )
}

export function WardTypeChart({ data }: { data: WardAnalytics["by_type"] }) {
  const chartData = data.map((d) => ({ type: WARD_LABELS[d.ward_type] ?? d.ward_type, order_count: d.order_count }))
  return (
    <ChartContainer config={typeConfig} className="h-[220px] w-full">
      <BarChart data={chartData} margin={{ left: 0, right: 4, top: 4, bottom: 4 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="type" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} />
        <YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11 }} width={44} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Bar dataKey="order_count" fill="var(--color-order_count)" radius={[3, 3, 0, 0]} />
      </BarChart>
    </ChartContainer>
  )
}


const regionOrdersConfig: ChartConfig = {
  order_count: { label: "Orders", color: "hsl(var(--chart-1))" },
}

export function RegionOrdersChart({ data }: { data: WardAnalytics["by_region_orders"] }) {
  const chartData = data.slice(0, 5).reverse().map((d) => ({ region: d.region, order_count: d.order_count }))
  return (
    <ChartContainer config={regionOrdersConfig} className="h-[220px] w-full">
      <BarChart data={chartData} layout="vertical" margin={{ left: 4, right: 24, top: 4, bottom: 4 }}>
        <CartesianGrid horizontal={false} />
        <YAxis dataKey="region" type="category" tickLine={false} axisLine={false} width={120} tick={{ fontSize: 11 }} />
        <XAxis type="number" tickLine={false} axisLine={false} tick={{ fontSize: 11 }} />
        <ChartTooltip content={<ChartTooltipContent hideLabel />} />
        <Bar dataKey="order_count" fill="var(--color-order_count)" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ChartContainer>
  )
}

