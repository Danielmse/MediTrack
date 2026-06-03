import type { Metadata } from "next"
import Link from "next/link"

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
        <div className="flex flex-col items-center gap-4 text-center">
          <h1 className="text-6xl font-bold tracking-tight">Medi<span className="text-blue-900">Track</span></h1>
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
        </div>

        {/* Feature cards */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 w-full max-w-2xl">
          {features.map((f) => (
            <Link key={f.href} href={f.href}>
              <Card className="h-full transition-colors hover:bg-accent cursor-pointer">
                <CardContent className="pt-4 flex flex-col gap-3">
                  <p className="font-medium">{f.title}</p>
                  <p className="text-sm text-muted-foreground leading-relaxed flex-1">{f.description}</p>
                  <span className="text-sm font-medium">View →</span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>

      </div>
    </div>
  )
}
