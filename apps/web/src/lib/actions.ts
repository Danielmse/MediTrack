"use server"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import {
  getMedicationDetails,
  getMedicationPackages,
  type MedicationDetails,
  type Package,
} from "./api"

export type ExpandedData = {
  details: MedicationDetails
  packages: Package[]
}

// Fetch substance, documents, and packages in parallel — all server-side.
export async function loadExpanded(
  nplid: string,
  live: boolean | undefined = undefined,
): Promise<ExpandedData> {
  const [details, packages] = await Promise.all([
    getMedicationDetails(nplid),
    getMedicationPackages(nplid, live),
  ])
  return { details, packages }
}
