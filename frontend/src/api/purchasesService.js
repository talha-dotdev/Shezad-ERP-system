import axiosClient from "./axiosClient.js";

/**
 * Purchases module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js).
 *
 * apps/purchases/urls.py registers four routers under the
 * "api/v1/purchases/" root mount (config/urls.py):
 *   /api/v1/purchases/purchases/       <- PurchaseOrder CRUD + actions
 *   /api/v1/purchases/receipts/        <- GoodsReceipt (read-only)
 *   /api/v1/purchases/returns/         <- PurchaseReturn + approve/process/cancel
 *   /api/v1/purchases/supplier-bills/  <- original supplier bill upload
 */
const PURCHASES_BASE = "/v1/purchases/purchases/";
const RECEIPTS_BASE = "/v1/purchases/receipts/";
const RETURNS_BASE = "/v1/purchases/returns/";
const SUPPLIER_BILLS_BASE = "/v1/purchases/supplier-bills/";

/* ---------------------------------------------------------------- */
/* Purchase Orders                                                    */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { search, ordering, supplier, status,
 *   payment_status, date_from, date_to, item, min_amount, max_amount,
 *   page, page_size }
 */
export async function listPurchases(params = {}) {
  const response = await axiosClient.get(PURCHASES_BASE, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getPurchase(id) {
  const response = await axiosClient.get(`${PURCHASES_BASE}${id}/`);
  return response.data;
}

/** @param {{supplier, warehouse, order_date?, expected_delivery_date?, payment_method?, payment_terms_days?, due_date?, transport_charges?, other_charges?, notes?, internal_remarks?, items: Array}} payload */
export async function createPurchase(payload, config = {}) {
  const response = await axiosClient.post(PURCHASES_BASE, payload, config);
  return response.data;
}

/** Only allowed while the purchase is still Draft (items included) —
 * header-only fields can be patched at other statuses too. */
/**
 * Per user request — editing a purchase that's already left Draft
 * status is now an Owner-Verified Sensitive Action (see
 * `purchase.edit_locked` in apps.accounts.sensitive_actions). `config`
 * (optional) is merged into the axios request — used to attach
 * `X-Owner-Verification-Token`; see useOwnerVerifiedAction.js /
 * PurchaseFormPage.jsx. Editing a still-Draft purchase needs no token.
 */
export async function updatePurchase(id, payload, config = {}) {
  const response = await axiosClient.patch(`${PURCHASES_BASE}${id}/`, payload, config);
  return response.data;
}

/** Only a Draft purchase can be deleted — cancel() otherwise. */
export async function deletePurchase(id) {
  await axiosClient.delete(`${PURCHASES_BASE}${id}/`);
}

export async function getPurchaseDashboard() {
  const response = await axiosClient.get(`${PURCHASES_BASE}dashboard/`);
  return response.data;
}

/** Draft -> Ordered. */
export async function orderPurchase(id) {
  const response = await axiosClient.post(`${PURCHASES_BASE}${id}/order/`, {});
  return response.data;
}

export async function cancelPurchase(id, reason = "") {
  const response = await axiosClient.post(`${PURCHASES_BASE}${id}/cancel/`, { reason });
  return response.data;
}

/** @param {{receipt_date?, notes?, lines: Array<{purchase_item, received_quantity, notes?}>}} payload */
export async function receivePurchase(id, payload) {
  const response = await axiosClient.post(`${PURCHASES_BASE}${id}/receive/`, payload);
  return response.data; // GoodsReceipt
}

export async function listPurchaseGoodsReceipts(id) {
  const response = await axiosClient.get(`${PURCHASES_BASE}${id}/goods-receipts/`);
  return response.data;
}

/** @param {{reason, return_date?, notes?, lines: Array<{purchase_item, returned_quantity, condition?, notes?}>}} payload */
export async function createPurchaseReturn(id, payload) {
  const response = await axiosClient.post(`${PURCHASES_BASE}${id}/create-return/`, payload);
  return response.data; // PurchaseReturn
}

export async function listPurchaseReturnsFor(id) {
  const response = await axiosClient.get(`${PURCHASES_BASE}${id}/returns/`);
  return response.data;
}

/** @param {{amount, method, payment_date?, reference?, notes?}} payload */
export async function recordPurchasePayment(id, payload) {
  const response = await axiosClient.post(`${PURCHASES_BASE}${id}/record-payment/`, payload);
  return response.data;
}

export async function listPurchasePayments(id) {
  const response = await axiosClient.get(`${PURCHASES_BASE}${id}/payments/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Goods Receipts (read-only ledger)                                  */
/* ---------------------------------------------------------------- */

/** @param {object} params - { purchase, ordering, page, page_size } */
export async function listGoodsReceipts(params = {}) {
  const response = await axiosClient.get(RECEIPTS_BASE, { params });
  return response.data;
}

export async function getGoodsReceipt(id) {
  const response = await axiosClient.get(`${RECEIPTS_BASE}${id}/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Purchase Returns                                                   */
/* ---------------------------------------------------------------- */

/** @param {object} params - { purchase, status, ordering, page, page_size } */
export async function listPurchaseReturns(params = {}) {
  const response = await axiosClient.get(RETURNS_BASE, { params });
  return response.data;
}

export async function getPurchaseReturn(id) {
  const response = await axiosClient.get(`${RETURNS_BASE}${id}/`);
  return response.data;
}

export async function approvePurchaseReturn(id) {
  const response = await axiosClient.post(`${RETURNS_BASE}${id}/approve/`, {});
  return response.data;
}

/** Approved -> Processed. Decreases inventory + supplier balance. */
export async function processPurchaseReturn(id) {
  const response = await axiosClient.post(`${RETURNS_BASE}${id}/process/`, {});
  return response.data;
}

export async function cancelPurchaseReturn(id) {
  const response = await axiosClient.post(`${RETURNS_BASE}${id}/cancel/`, {});
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Supplier Bills (original uploaded document)                        */
/* ---------------------------------------------------------------- */

export async function listSupplierBills(purchaseId) {
  const response = await axiosClient.get(SUPPLIER_BILLS_BASE, {
    params: { purchase: purchaseId },
  });
  return response.data;
}

/**
 * payload must be a FormData instance (file upload). See
 * suppliersService.js's uploadSupplierDocument for why Content-Type is
 * set to `undefined` rather than omitted or hardcoded — same reasoning
 * applies here verbatim.
 */
export async function uploadSupplierBill(payload) {
  const response = await axiosClient.post(SUPPLIER_BILLS_BASE, payload, {
    headers: { "Content-Type": undefined },
  });
  return response.data;
}

/** Soft-delete — see SupplierBillViewSet.perform_destroy on the backend. */
export async function deleteSupplierBill(id) {
  await axiosClient.delete(`${SUPPLIER_BILLS_BASE}${id}/`);
}
