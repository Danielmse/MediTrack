// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import type { Metadata } from "next"
import Link from "next/link"
import { ChevronRightIcon } from "lucide-react"

import { Card, CardContent } from "@/components/ui/card"

export const metadata: Metadata = { title: "Home" }

const features = [
  {
    title: "Medication catalog",
    description: "Semantic search across the full Swedish NPL register. Filter by form, route, substance, and availability.",
    href: "/",
  },
  {
    title: "Ward management",
    description: "282 care units with real-time stock cards. Spot below-par items and drill into order history per ward.",
    href: "/wards",
  },
  {
    title: "Order tracking",
    description: "Full order lifecycle from draft to delivery. Line-item detail, backorder flags, and on-time performance.",
    href: "/orders",
  },
  {
    title: "Analytics",
    description: "Monthly order trends, supplier concentration, ward type distribution, and regional stock health.",
    href: "/overview/orders",
  },
]

export default function HomePage() {
  return (
    <div className="h-full flex flex-col overflow-y-auto">
      <div className="flex flex-col items-center justify-center gap-12 px-6 py-20">

        {/* Logo + tagline */}
        <div className="flex flex-col items-center gap-6 text-center">
          <h1 className="text-6xl font-bold tracking-tight border-[4px] border-blue-900 rounded-md px-2 py-1 inline-block">Medi<span className="text-blue-900">Track</span></h1>
          <div className="flex items-center gap-3 w-full max-w-xl">
            <div className="flex-1 h-px bg-border" />
            <div className="flex-1 h-px bg-border" />
          </div>
          <p className="text-sm text-muted-foreground max-w-xl leading-relaxed text-center">
            MediTrack is a medication catalog and ordering tool for hospital ward staff.
            Search retrieves and ranks products from the Swedish NPL register (Läkemedelsverket)
            and surfaces text from approved Summaries of Product Characteristics (SmPC).
            Results are information retrieved from approved regulatory sources — not clinical recommendations.
            Prescribing and all clinical decisions rest entirely with the licensed healthcare professional,
            who should verify against the current SmPC. MediTrack is not a medical device and is not
            intended to support diagnosis or treatment decisions. Ordering and stock data shown are
            synthetic and do not represent any real facility.
          </p>
          <div className="flex items-center gap-3 w-full max-w-xl">
            <div className="flex-1 h-px bg-border" />
            <Link href="/info/scope" className="inline-flex items-center gap-0.5 text-sm text-muted-foreground hover:text-foreground transition-colors shrink-0">
              Read more <ChevronRightIcon className="size-3.5" />
            </Link>
            <div className="flex-1 h-px bg-border" />
          </div>
        </div>

        {/* Feature cards */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 w-full max-w-2xl">
          {features.map((f) => (
            <Link key={f.href} href={f.href}>
              <Card className="h-full transition-colors hover:bg-accent cursor-pointer">
                <CardContent className="pt-4 flex flex-col gap-3">
                  <p className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">{f.title}</p>
                  <p className="text-sm text-muted-foreground leading-relaxed flex-1">{f.description}</p>
                  <span className="flex items-center gap-1 text-sm font-medium">
                    View <ChevronRightIcon className="size-3.5" />
                  </span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>

      </div>
    </div>
  )
}
