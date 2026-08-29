import axiosClient from "./axiosClient.js";

/**
 * Sales module API calls. Authorization (and, for Sales, the step-up
 * header — see axiosClient.js's STEP_UP_SCOPES_BY_PATH) are attached
 * automatically by axiosClient's interceptors, same as every other
 * module's service file.
 */
const ORDERS = "/v1/sales/orders/";
const DELIVERIES = "/v1/sales/deliveries/";
const RETURNS = "/v1/sales/returns/";
const PAYMENTS = "/v1/sales/payments/";
const DOCUMENTS = "/v1/sales/documents/";

// ---------------------------------------------------------------------
// Sales Orders
// ---------------------------------------------------------------------

/**
 * @param {object} params - { search, ordering, status, payment_status,
 *   customer, page, page_size }
 */
export async function listSalesOrders(params = {}) {
  const response = await axiosClient.get(ORDERS, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getSalesOrder(id) {
  const response = await axiosClient.get(`${ORDERS}${id}/`);
  return response.data;
}

export async function createSalesOrder(payload, config = {}) {
  const response = await axiosClient.post(ORDERS, payload, config);
  return response.data;
}

/**
 * Per user request — editing a sale that's already left Draft status is
 * now an Owner-Verified Sensitive Action (see `sale.edit_locked` in
 * apps.accounts.sensitive_actions). `config` (optional) is merged into
 * the axios request — used to attach `X-Owner-Verification-Token`; see
 * useOwnerVerifiedAction.js / SalesOrderFormPage.jsx. Editing a
 * still-Draft sale needs no token at all.
 */
export async function updateSalesOrder(id, payload, config = {}) {
  const response = await axiosClient.put(`${ORDERS}${id}/`, payload, config);
  return response.data;
}

/**
 * `config` (optional) is merged straight into the axios request — used
 * to attach `X-Owner-Verification-Token` when confirming a below-cost
 * sale (Pre-handover fix, Problem 3 — see useOwnerVerifiedAction.js).
 * A 403 with error.code "owner_verification_required" carries
 * error.details = {action, target_id, below_cost_items} — the caller
 * doesn't need to compute target_id itself, just read it out of the
 * error (see SalesOrderDetailPage.jsx's handleConfirmAction).
 */
export async function confirmSalesOrder(id, config = {}) {
  const response = await axiosClient.post(`${ORDERS}${id}/confirm/`, {}, config);
  return response.data;
}

export async function cancelSalesOrder(id, reason = "") {
  const response = await axiosClient.post(`${ORDERS}${id}/cancel/`, { reason });
  return response.data;
}

export async function completeSalesOrder(id) {
  const response = await axiosClient.post(`${ORDERS}${id}/complete/`, {});
  return response.data;
}

export async function getSalesInvoice(id) {
  const response = await axiosClient.get(`${ORDERS}${id}/invoice/`);
  return response.data;
}

export async function getSalesDashboard() {
  const response = await axiosClient.get(`${ORDERS}dashboard/`);
  return response.data;
}

// ---------------------------------------------------------------------
// Deliveries
// ---------------------------------------------------------------------

export async function listSalesDeliveries(saleId, params = {}) {
  const response = await axiosClient.get(DELIVERIES, { params: { sale: saleId, ...params } });
  return response.data;
}

/** payload: { sale, warehouse?, delivery_date?, delivery_notes?, items: [{sales_item, quantity}] } */
export async function createSalesDelivery(payload) {
  const response = await axiosClient.post(DELIVERIES, payload);
  return response.data;
}

// ---------------------------------------------------------------------
// Returns
// ---------------------------------------------------------------------

export async function listSalesReturns(saleId, params = {}) {
  const response = await axiosClient.get(RETURNS, { params: { ...(saleId ? { sale: saleId } : {}), ...params } });
  return response.data;
}

/** payload: { sale, return_date?, reason?, condition?, notes?, items: [{sales_item, quantity, condition?, notes?}] } */
export async function requestSalesReturn(payload) {
  const response = await axiosClient.post(RETURNS, payload);
  return response.data;
}

export async function approveSalesReturn(id) {
  const response = await axiosClient.post(`${RETURNS}${id}/approve/`, {});
  return response.data;
}

/** payload: { warehouse?, refund_amount?, refund_method?, deduction_amount?, deduction_notes? } */
export async function processSalesReturn(id, payload = {}) {
  const response = await axiosClient.post(`${RETURNS}${id}/process/`, payload);
  return response.data;
}

export async function cancelSalesReturn(id, reason = "") {
  const response = await axiosClient.post(`${RETURNS}${id}/cancel/`, { reason });
  return response.data;
}

// ---------------------------------------------------------------------
// Payments
// ---------------------------------------------------------------------

export async function listSalesPayments(saleId, params = {}) {
  const response = await axiosClient.get(PAYMENTS, { params: { sale: saleId, ...params } });
  return response.data;
}

/** payload: { sale, amount, payment_method, payment_date?, reference_number?, notes? } */
export async function recordSalesPayment(payload) {
  const response = await axiosClient.post(PAYMENTS, payload);
  return response.data;
}

export async function cancelSalesPayment(id, reason = "") {
  const response = await axiosClient.post(`${PAYMENTS}${id}/cancel/`, { reason });
  return response.data;
}

// ---------------------------------------------------------------------
// Customer-provided documents
// ---------------------------------------------------------------------

export async function listSalesDocuments(saleId, params = {}) {
  const response = await axiosClient.get(DOCUMENTS, { params: { sale: saleId, ...params } });
  return response.data;
}

export async function uploadSalesDocument(saleId, file, documentType = "customer_invoice", notes = "", salesReturnId = null) {
  const formData = new FormData();
  formData.append("sale", saleId);
  formData.append("document_type", documentType);
  formData.append("file", file);
  if (notes) formData.append("notes", notes);
  if (salesReturnId) formData.append("sales_return", salesReturnId);
  const response = await axiosClient.post(DOCUMENTS, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function deleteSalesDocument(id) {
  await axiosClient.delete(`${DOCUMENTS}${id}/`);
}
