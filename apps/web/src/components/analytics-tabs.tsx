// Copyright 2026 Daniel Maturana — see LICENSE for terms.
import Link from "next/link"
import { cn } from "@/lib/utils"

export function AnalyticsTabs({ active }: { active: "orders" | "wards" }) {
  const tabs = [
    { label: "Orders", href: "/overview/orders", key: "orders" },
    { label: "Wards",  href: "/overview/wards",  key: "wards" },
  ] as const

  return (
    <div className="inline-flex h-8 items-center justify-center rounded-md bg-muted p-0.5 text-muted-foreground">
      {tabs.map((t) => (
        <Link
          key={t.key}
          href={t.href}
          className={cn(
            "inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1 text-sm font-medium transition-all",
            active === t.key
              ? "bg-background text-foreground shadow-sm"
              : "hover:text-foreground"
          )}
        >
          {t.label}
        </Link>
      ))}
    </div>
  )
}
