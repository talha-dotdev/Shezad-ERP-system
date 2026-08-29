import axiosClient from "./axiosClient.js";

/**
 * Inventory module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js).
 *
 * apps/inventory/urls.py registers two routers under the
 * "api/v1/inventory/" root mount (config/urls.py):
 *   /api/v1/inventory/items/   <- Item CRUD
 *   /api/v1/inventory/stock/   <- Stock CRUD
 */
const ITEMS_BASE = "/v1/inventory/items/";
const STOCK_BASE = "/v1/inventory/stock/";

/* ---------------------------------------------------------------- */
/* Items                                                              */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { search, ordering, category, is_active,
 *   warehouse, stock_status, archived, page, page_size }
 */
export async function listItems(params = {}) {
  const response = await axiosClient.get(ITEMS_BASE, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getItem(id) {
  const response = await axiosClient.get(`${ITEMS_BASE}${id}/`);
  return response.data;
}

export async function createItem(payload) {
  const response = await axiosClient.post(ITEMS_BASE, payload);
  return response.data;
}

export async function updateItem(id, payload, config = {}) {
  const response = await axiosClient.patch(`${ITEMS_BASE}${id}/`, payload, config);
  return response.data;
}

/** Soft delete (archive). */
export async function archiveItem(id) {
  await axiosClient.delete(`${ITEMS_BASE}${id}/`);
}

export async function restoreItem(id) {
  const response = await axiosClient.post(`${ITEMS_BASE}${id}/restore/`, {});
  return response.data;
}

export async function getInventoryOverview() {
  const response = await axiosClient.get(`${ITEMS_BASE}overview/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Stock                                                              */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { item, warehouse, category, search,
 *   stock_status, ordering, page, page_size }
 */
export async function listStock(params = {}) {
  const response = await axiosClient.get(STOCK_BASE, { params });
  return response.data;
}

export async function createStock(payload) {
  const response = await axiosClient.post(STOCK_BASE, payload);
  return response.data;
}

export async function updateStock(id, payload) {
  const response = await axiosClient.patch(`${STOCK_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteStock(id) {
  await axiosClient.delete(`${STOCK_BASE}${id}/`);
}

/**
 * Inventory Security update (per user request) — Receive/Issue/Adjust on
 * an existing Stock row are now Owner-OTP-protected sensitive actions,
 * same as Add Opening Stock below. `config` (optional) is merged into
 * the axios request — used to attach `X-Owner-Verification-Token` (see
 * useOwnerVerifiedAction.js / StockPage.jsx).
 * @param {string} stockId
 * @param {{quantity: string|number, unit_cost?: string|number, reference?: string, reason?: string}} payload
 */
export async function receiveStock(stockId, payload, config = {}) {
  const response = await axiosClient.post(`${STOCK_BASE}${stockId}/receive/`, payload, config);
  return response.data; // { stock, movement }
}

/** See receiveStock's docstring — same `config` pattern.
 * @param {{quantity: string|number, reference?: string, reason?: string}} payload */
export async function issueStock(stockId, payload, config = {}) {
  const response = await axiosClient.post(`${STOCK_BASE}${stockId}/issue/`, payload, config);
  return response.data; // { stock, movement }
}

/** See receiveStock's docstring — same `config` pattern.
 * @param {{counted_quantity: string|number, reason: string, reference?: string}} payload */
export async function adjustStock(stockId, payload, config = {}) {
  const response = await axiosClient.post(`${STOCK_BASE}${stockId}/adjust/`, payload, config);
  return response.data; // { stock, movement }
}

/**
 * Inventory Security update — the dedicated, Owner-OTP-protected "Add
 * Opening Stock" entry point (StockViewSet.add_opening_stock), replacing
 * the old two-step createStock()+receiveStock() flow. Unlike
 * receiveStock() above, `unit_cost` is REQUIRED here — the backend
 * rejects the request without it. `config` (optional) is merged into
 * the axios request — used to attach `X-Owner-Verification-Token`
 * (see useOwnerVerifiedAction.js).
 * @param {{item: string, warehouse: string, quantity: string|number, unit_cost: string|number, reference?: string, reason?: string}} payload
 */
export async function addOpeningStock(payload, config = {}) {
  const response = await axiosClient.post(`${STOCK_BASE}opening-stock/`, payload, config);
  return response.data; // { stock, movement }
}

/* ---------------------------------------------------------------- */
/* Stock Movements (read-only ledger)                                */
/* ---------------------------------------------------------------- */

const MOVEMENTS_BASE = "/v1/inventory/movements/";

/**
 * @param {object} params - { item, warehouse, movement_type, date_from,
 *   date_to, ordering, page, page_size }
 */
export async function listStockMovements(params = {}) {
  const response = await axiosClient.get(MOVEMENTS_BASE, { params });
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Stock Transfers                                                    */
/* ---------------------------------------------------------------- */

const TRANSFERS_BASE = "/v1/inventory/transfers/";

/** @param {object} params - { status, item, warehouse, ordering, page, page_size } */
export async function listStockTransfers(params = {}) {
  const response = await axiosClient.get(TRANSFERS_BASE, { params });
  return response.data;
}

/** @param {{item, source_warehouse, destination_warehouse, quantity, reference?, reason?}} payload */
export async function createStockTransfer(payload) {
  const response = await axiosClient.post(TRANSFERS_BASE, payload);
  return response.data;
}

export async function updateStockTransfer(id, payload) {
  const response = await axiosClient.patch(`${TRANSFERS_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteStockTransfer(id) {
  await axiosClient.delete(`${TRANSFERS_BASE}${id}/`);
}

export async function submitStockTransfer(id) {
  const response = await axiosClient.post(`${TRANSFERS_BASE}${id}/submit/`, {});
  return response.data;
}

export async function completeStockTransfer(id) {
  const response = await axiosClient.post(`${TRANSFERS_BASE}${id}/complete/`, {});
  return response.data;
}

export async function cancelStockTransfer(id) {
  const response = await axiosClient.post(`${TRANSFERS_BASE}${id}/cancel/`, {});
  return response.data;
}
