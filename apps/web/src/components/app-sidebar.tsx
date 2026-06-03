"use client"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import * as React from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"

import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

const navItems = [
  { title: "Home",        url: "/home" },
  { title: "Analytics",   url: "/overview/orders" },
  { title: "Medications", url: "/" },
  { title: "Wards",       url: "/wards" },
  { title: "Orders",      url: "/orders" },
  { title: "Info",        url: "/info/scope" },
]

function isActive(pathname: string, url: string) {
  if (url === "/") return pathname === "/"
  const segment = "/" + url.split("/")[1]
  return pathname.startsWith(segment)
}

export function AppSidebar(props: React.ComponentProps<typeof Sidebar>) {
  const pathname = usePathname()
  return (
    <Sidebar collapsible="offcanvas" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              className="data-[slot=sidebar-menu-button]:p-1.5!"
              render={<Link href="/" />}
            >
              <span className="text-base font-semibold border border-blue-900 rounded px-1 py-px">Medi<span className="text-blue-900">Track</span></span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              {navItems.map((item) => (
                <SidebarMenuItem key={item.title}>
                  <SidebarMenuButton
                    tooltip={item.title}
                    render={<Link href={item.url} />}
                  >
                    <span className={isActive(pathname, item.url) ? "underline underline-offset-2" : ""}>
                      {item.title}
                    </span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
    </Sidebar>
  )
}
