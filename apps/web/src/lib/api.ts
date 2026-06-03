// Copyright 2026 Daniel Maturana — see LICENSE for terms.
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
export async function searchMedications(
  q: string,
  limit = 25,
  filters: Pick<ListParams, "form" | "route" | "hasSubstance" | "hasDocs" | "hasPackages"> = {},
): Promise<MedicationHit[]> {
  const qs = new URLSearchParams({ q, limit: String(limit) })
  if (filters.form) qs.set("form", filters.form)
  if (filters.route) qs.set("route", filters.route)
  if (filters.hasSubstance) qs.set("has_substance", "true")
  if (filters.hasDocs) qs.set("has_docs", "true")
  if (filters.hasPackages) qs.set("has_packages", "true")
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

// ---------------------------------------------------------------------------
// Ordering
// ---------------------------------------------------------------------------

export type Ward = {
  id: number
  name: string
  code: string
  type: "avdelning" | "mottagning" | "iva" | "vardcentral" | "aldreboende" | "akuten"
  specialty: string | null
  region: string
  bed_count: number | null
  preferred_supplier_id: number | null
}

export type WardPage = { items: Ward[]; total: number; limit: number; offset: number }

export type Supplier = { id: number; name: string; code: string; city: string | null; region: string | null; avg_transit_days: number }

export type StockCard = {
  ward_id: number
  nplpackid: string
  medication_name: string | null
  pack_text: string | null
  quantity_on_hand: number
  par_level: number | null
  max_level: number | null
  last_counted_at: string | null
}

export type OrderStatus = "creating" | "ordered" | "fulfilling" | "shipped" | "in_route" | "received" | "cancelled"

export type Order = {
  id: number
  reference_no: string
  ward_id: number
  supplier_id: number
  status: OrderStatus
  created_at: string
  submitted_at: string | null
  confirmed_at: string | null
  shipped_at: string | null
  expected_delivery_date: string | null
  delivered_at: string | null
  on_time: boolean | null
  shipment_mode: string | null
  freight_cost_sek: string | null
}

export type OrderLine = {
  id: number
  nplpackid: string
  medication_name: string | null
  pack_text: string | null
  quantity_ordered: number
  quantity_shipped: number | null
  quantity_delivered: number | null
  unit_price_sek: string
  total_price_sek: string | null
  backorder: boolean
}

export type OrderDetail = Order & { lines: OrderLine[] }
export type OrderPage = { items: Order[]; total: number; limit: number; offset: number }

export async function listWards(params: { region?: string; type?: string; limit?: number; offset?: number } = {}): Promise<WardPage> {
  const qs = new URLSearchParams()
  if (params.region) qs.set("region", params.region)
  if (params.type) qs.set("type", params.type)
  qs.set("limit", String(params.limit ?? 50))
  qs.set("offset", String(params.offset ?? 0))
  const res = await fetch(`${API_URL}/wards?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`wards request failed: ${res.status}`)
  return res.json()
}

export async function getWard(id: number): Promise<Ward> {
  const res = await fetch(`${API_URL}/wards/${id}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`ward request failed: ${res.status}`)
  return res.json()
}

export async function getWardStock(wardId: number): Promise<StockCard[]> {
  const res = await fetch(`${API_URL}/wards/${wardId}/stock`, { cache: "no-store" })
  if (!res.ok) throw new Error(`stock request failed: ${res.status}`)
  return res.json()
}

export async function getWardOrders(wardId: number, params: { status?: string; limit?: number; offset?: number } = {}): Promise<OrderPage> {
  const qs = new URLSearchParams()
  if (params.status) qs.set("status", params.status)
  qs.set("limit", String(params.limit ?? 25))
  qs.set("offset", String(params.offset ?? 0))
  const res = await fetch(`${API_URL}/wards/${wardId}/orders?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`ward orders request failed: ${res.status}`)
  return res.json()
}

export async function listSuppliers(): Promise<Supplier[]> {
  const res = await fetch(`${API_URL}/suppliers`, { cache: "no-store" })
  if (!res.ok) throw new Error(`suppliers request failed: ${res.status}`)
  return res.json()
}

export async function listOrders(params: { ward_id?: number; supplier_id?: number; status?: string; limit?: number; offset?: number } = {}): Promise<OrderPage> {
  const qs = new URLSearchParams()
  if (params.ward_id) qs.set("ward_id", String(params.ward_id))
  if (params.supplier_id) qs.set("supplier_id", String(params.supplier_id))
  if (params.status) qs.set("status", params.status)
  qs.set("limit", String(params.limit ?? 25))
  qs.set("offset", String(params.offset ?? 0))
  const res = await fetch(`${API_URL}/orders?${qs}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`orders request failed: ${res.status}`)
  return res.json()
}

export async function getOrder(id: number): Promise<OrderDetail> {
  const res = await fetch(`${API_URL}/orders/${id}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`order request failed: ${res.status}`)
  return res.json()
}

export type DashboardStats = {
  total_wards: number
  active_packages: number
  below_par_items: number
  open_orders: number
  order_by_status: { status: string; count: number }[]
  stock_by_type: { type: string; total: number; below_par: number }[]
  top_below_par_wards: { ward_id: number; ward_name: string; ward_code: string; ward_type: string; below_par_count: number }[]
}

export async function getDashboard(): Promise<DashboardStats> {
  const res = await fetch(`${API_URL}/dashboard`, { cache: "no-store" })
  if (!res.ok) throw new Error(`dashboard request failed: ${res.status}`)
  return res.json()
}

export type MonthlyOrderStat = { month: string; count: number; on_time: number; with_timing: number }
export type OrderAnalytics = {
  by_month: MonthlyOrderStat[]
  by_supplier: { supplier_name: string; order_count: number }[]
}
export type WardAnalytics = {
  by_month: MonthlyOrderStat[]
  by_type: { ward_type: string; order_count: number }[]
  top_wards: { ward_id: number; ward_name: string; ward_code: string; ward_type: string; order_count: number }[]
  avg_units_by_month: { month: string; avg_lines: number }[]
  by_region_orders: { region: string; order_count: number }[]
}

export async function getOrderAnalytics(params: { year?: string; supplier_id?: string } = {}): Promise<OrderAnalytics> {
  const qs = new URLSearchParams()
  if (params.year) qs.set("year", params.year)
  if (params.supplier_id) qs.set("supplier_id", params.supplier_id)
  const res = await fetch(`${API_URL}/analytics/orders${qs.toString() ? `?${qs}` : ""}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`order analytics failed: ${res.status}`)
  return res.json()
}

export async function getWardAnalytics(params: { type?: string; region?: string } = {}): Promise<WardAnalytics> {
  const qs = new URLSearchParams()
  if (params.type) qs.set("type", params.type)
  if (params.region) qs.set("region", params.region)
  const res = await fetch(`${API_URL}/analytics/wards${qs.toString() ? `?${qs}` : ""}`, { cache: "no-store" })
  if (!res.ok) throw new Error(`ward analytics failed: ${res.status}`)
  return res.json()
}
