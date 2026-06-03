"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { usePathname } from "next/navigation"

import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"

const TITLES: { pattern: RegExp; label: string }[] = [
  { pattern: /^\/home/,           label: "Home" },
  { pattern: /^\/info/,            label: "Info" },
  { pattern: /^\/overview/,       label: "Analytics" },
  { pattern: /^\/wards\/\d+/,     label: "Wards" },
  { pattern: /^\/wards/,          label: "Wards" },
  { pattern: /^\/orders\/\d+/,    label: "Orders" },
  { pattern: /^\/orders/,         label: "Orders" },
  { pattern: /^\/$/,              label: "Medications" },
]

function getTitle(pathname: string): string {
  return TITLES.find((t) => t.pattern.test(pathname))?.label ?? "MediTrack"
}

export function SiteHeader() {
  const pathname = usePathname()

  return (
    <header className="flex h-(--header-height) shrink-0 items-center gap-2 border-b transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-(--header-height)">
      <div className="flex w-full items-center gap-1 px-4 lg:gap-2 lg:px-6">
        <SidebarTrigger className="-ml-1" />
        <Separator
          orientation="vertical"
          className="mx-2 h-4 data-vertical:self-auto"
        />
        <h1 className="text-base font-medium">{getTitle(pathname)}</h1>
        {pathname === "/" && (
          <>
            <Separator orientation="vertical" className="mx-2 h-4 data-vertical:self-auto" />
            <span className="hidden sm:block text-xs text-muted-foreground">
              Returns ranked matches from approved regulatory data, not recommendations — verify against the current SmPC.
            </span>
          </>
        )}
      </div>
    </header>
  )
}
