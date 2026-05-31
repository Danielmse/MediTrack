const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"

export type Medication = {
  nplid: string
  name: string
  atc: string
  form: string
  form_name: string
  strength: string | null
  route: string | null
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
  limit?: number
  offset?: number
}

export async function listMedications(params: ListParams = {}): Promise<MedicationPage> {
  const qs = new URLSearchParams()
  if (params.q) qs.set("q", params.q)
  if (params.atc) qs.set("atc", params.atc)
  qs.set("limit", String(params.limit ?? 20))
  qs.set("offset", String(params.offset ?? 0))

  const res = await fetch(`${API_URL}/medications?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`medications request failed: ${res.status}`)
  return res.json()
}
