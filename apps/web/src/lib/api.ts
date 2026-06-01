const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"

export type Medication = {
  nplid: string
  name: string
  atc: string
  form: string
  form_name: string
  strength: string | null
  route: string | null
  substance_name: string | null
}

export type MedicationPage = {
  items: Medication[]
  total: number
  limit: number
  offset: number
}

export type ListParams = {
  q?: string
  atc?: string
  form?: string
  route?: string
  hasSubstance?: boolean
  hasDocs?: boolean
  hasPackages?: boolean
  limit?: number
  offset?: number
}

export async function listMedications(params: ListParams = {}): Promise<MedicationPage> {
  const qs = new URLSearchParams()
  if (params.q) qs.set("q", params.q)
  if (params.atc) qs.set("atc", params.atc)
  if (params.form) qs.set("form", params.form)
  if (params.route) qs.set("route", params.route)
  if (params.hasSubstance) qs.set("has_substance", "true")
  if (params.hasDocs) qs.set("has_docs", "true")
  if (params.hasPackages) qs.set("has_packages", "true")
  qs.set("limit", String(params.limit ?? 20))
  qs.set("offset", String(params.offset ?? 0))

  const res = await fetch(`${API_URL}/medications?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`medications request failed: ${res.status}`)
  return res.json()
}

// A semantic-search hit: a medication plus its 0–1 relevance score.
export type MedicationHit = Medication & { score: number }

// Semantic search over the embeddings — ranks by what a medication treats and contains,
// not just a name substring. Returns hits already ordered by relevance.
export async function searchMedications(q: string, limit = 25): Promise<MedicationHit[]> {
  const qs = new URLSearchParams({ q, limit: String(limit) })
  const res = await fetch(`${API_URL}/medications/search?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`search request failed: ${res.status}`)
  return res.json()
}

// An orderable package (SKU) under a medication. status/orderable derive from withdrawal_date.
export type Package = {
  nplpackid: string
  nplid: string
  pack_text: string
  withdrawal_date: string | null
  status: "active" | "scheduled" | "withdrawn"
  orderable: boolean
}

export async function getMedicationPackages(
  nplid: string,
  live?: boolean,
): Promise<Package[]> {
  const qs = live != null ? `?live=${live}` : ""
  const res = await fetch(`${API_URL}/medications/${nplid}/packages${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`packages request failed: ${res.status}`)
  return res.json()
}

export type Substance = {
  mpa_id: string
  name_sv: string
  name_en: string | null
}

export type MedicationDocument = {
  id: string
  name: string
  language: string
  version_date: string | null
  text: string | null
}

export type MedicationDetails = {
  substance: Substance | null
  documents: MedicationDocument[]
}

export async function getMedicationDetails(nplid: string): Promise<MedicationDetails> {
  const res = await fetch(`${API_URL}/medications/${nplid}/details`, { cache: "no-store" })
  if (!res.ok) throw new Error(`details request failed: ${res.status}`)
  return res.json()
}
