"use server"

import { getMedicationPackages, type Package } from "./api"

// Server action: lets the client expand a row to load its packages without the browser
// calling the internal API directly (the fetch runs server-side — no CORS, no exposed host).
export async function loadPackages(nplid: string): Promise<Package[]> {
  return getMedicationPackages(nplid)
}
