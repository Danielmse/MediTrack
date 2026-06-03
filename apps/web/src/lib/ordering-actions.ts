"use server"
// Copyright 2026 Daniel Maturana — see LICENSE for terms.

import { getOrder, getWardOrders, getWardStock, type OrderDetail, type StockCard, type OrderPage } from "./api"

export type OrderExpanded = {
  lines: OrderDetail["lines"]
  total_value: number
  backorder_count: number
}

export type WardExpanded = {
  stock: StockCard[]
  below_par: number
  recent_orders: OrderPage
}

export async function loadOrderExpanded(orderId: number): Promise<OrderExpanded> {
  const order = await getOrder(orderId)
  const total_value = order.lines.reduce(
    (sum, l) => sum + (l.total_price_sek ? parseFloat(l.total_price_sek) : 0), 0
  )
  return { lines: order.lines, total_value, backorder_count: order.lines.filter(l => l.backorder).length }
}

export async function loadWardExpanded(wardId: number): Promise<WardExpanded> {
  const [stock, recent_orders] = await Promise.all([
    getWardStock(wardId),
    getWardOrders(wardId, { limit: 5 }),
  ])
  return { stock, below_par: stock.filter(s => s.par_level != null && s.quantity_on_hand < s.par_level!).length, recent_orders }
}
