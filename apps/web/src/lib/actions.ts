"use server"

import { getMedicationPackages, type Package } from "./api"

// Server action: lets the client expand a row to load its packages without the browser
// calling the internal API directly (the fetch runs server-side — no CORS, no exposed host).
// live=true → orderable only, live=false → withdrawn only, live=undefined → all.
// Defaults to true (active only) when the status filter is "active".
export async function loadPackages(nplid: string, live: boolean | undefined = true): Promise<Package[]> {
  return getMedicationPackages(nplid, live)
}
