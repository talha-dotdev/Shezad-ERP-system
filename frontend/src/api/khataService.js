import axiosClient from "./axiosClient.js";

/**
 * Khata module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js).
 *
 * apps/khata/urls.py registers these under the "api/v1/khata/" root
 * mount (config/urls.py):
 *   /api/v1/khata/dashboard/
 *   /api/v1/khata/transactions/
 *   /api/v1/khata/statements/customer/{id}/
 *   /api/v1/khata/statements/supplier/{id}/
 *   /api/v1/khata/statements/employee/{id}/  <- read-only; the real CRUD
 *                                                lives at /api/v1/employees/
 *                                                (ledger-entries/, advances/)
 *   /api/v1/khata/loans/                <- Loan CRUD + repay/cancel/statement/documents/dashboard
 *   /api/v1/khata/payments/             <- KhataPayment ("other" standalone only) CRUD + cancel
 *   /api/v1/khata/adjustments/          <- KhataAdjustment CRUD + reverse
 *   /api/v1/khata/receipts/{source}/{id}/  <- printable receipts, works
 *                                              across khata-payment,
 *                                              employee-ledger-entry,
 *                                              sales-payment,
 *                                              purchase-payment,
 *                                              loan-repayment
 */
const DASHBOARD_URL = "/v1/khata/dashboard/";
const TRANSACTIONS_URL = "/v1/khata/transactions/";
const LOANS_BASE = "/v1/khata/loans/";
const PAYMENTS_BASE = "/v1/khata/payments/";
const ADJUSTMENTS_BASE = "/v1/khata/adjustments/";

/* ---------------------------------------------------------------- */
/* Dashboard / Transactions                                          */
/* ---------------------------------------------------------------- */

export async function getKhataDashboard() {
  const response = await axiosClient.get(DASHBOARD_URL);
  return response.data;
}

/** @param {object} params - { account_type, date_from, date_to, page, page_size } */
export async function listKhataTransactions(params = {}) {
  const response = await axiosClient.get(TRANSACTIONS_URL, { params });
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Statements                                                        */
/* ---------------------------------------------------------------- */

export async function getCustomerStatement(customerId, params = {}) {
  const response = await axiosClient.get(`/v1/khata/statements/customer/${customerId}/`, { params });
  return response.data;
}

export async function getSupplierStatement(supplierId, params = {}) {
  const response = await axiosClient.get(`/v1/khata/statements/supplier/${supplierId}/`, { params });
  return response.data;
}

/**
 * Read-only — matches CustomerStatementView/SupplierStatementView. The
 * actual employee ledger CRUD (record credit/payment/advance, cancel)
 * lives in employeesService.js (getEmployeeKhata, recordEmployeeCredit,
 * recordEmployeePayment, etc.) since apps.employees owns that data.
 */
export async function getEmployeeStatement(employeeId, params = {}) {
  const response = await axiosClient.get(`/v1/khata/statements/employee/${employeeId}/`, { params });
  return response.data;
}

export async function getLoanStatement(loanId) {
  const response = await axiosClient.get(`${LOANS_BASE}${loanId}/statement/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Loans                                                              */
/* ---------------------------------------------------------------- */

/** @param {object} params - { search, ordering, direction, status, date_from, date_to, outstanding_only, page, page_size } */
export async function listLoans(params = {}) {
  const response = await axiosClient.get(LOANS_BASE, { params });
  return response.data;
}

export async function getLoan(id) {
  const response = await axiosClient.get(`${LOANS_BASE}${id}/`);
  return response.data;
}

/** @param {{direction, counterparty_name, counterparty_type?, counterparty_phone?, counterparty_address?, principal_amount, loan_date?, due_date?, interest_type?, interest_value?, purpose?, reference?, notes?}} payload */
export async function createLoan(payload) {
  const response = await axiosClient.post(LOANS_BASE, payload);
  return response.data;
}

/** @param {{amount, payment_method, payment_date?, reference?, notes?}} payload */
export async function repayLoan(id, payload) {
  const response = await axiosClient.post(`${LOANS_BASE}${id}/repay/`, payload);
  return response.data;
}

export async function cancelLoanRepayment(loanId, repaymentId, reason = "") {
  const response = await axiosClient.post(`${LOANS_BASE}${loanId}/repayments/${repaymentId}/cancel/`, { reason });
  return response.data;
}

export async function cancelLoan(id, reason = "") {
  const response = await axiosClient.post(`${LOANS_BASE}${id}/cancel/`, { reason });
  return response.data;
}

export async function uploadLoanDocument(loanId, formData) {
  const response = await axiosClient.post(`${LOANS_BASE}${loanId}/documents/`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function getLoanDashboard() {
  const response = await axiosClient.get(`${LOANS_BASE}dashboard/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Khata Payments (standalone "other" only — see PaymentsPage.jsx)   */
/* ---------------------------------------------------------------- */

/** @param {object} params - { search, ordering, direction, payment_method, date_from, date_to, page, page_size } */
export async function listKhataPayments(params = {}) {
  const response = await axiosClient.get(PAYMENTS_BASE, { params });
  return response.data;
}

/** @param {{direction, account_name, amount, payment_method, payment_date?, reference?, notes?}} payload */
export async function createKhataPayment(payload) {
  const response = await axiosClient.post(PAYMENTS_BASE, payload);
  return response.data;
}

export async function cancelKhataPayment(id, reason = "") {
  const response = await axiosClient.post(`${PAYMENTS_BASE}${id}/cancel/`, { reason });
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Adjustments                                                       */
/* ---------------------------------------------------------------- */

/** @param {object} params - { search, ordering, party_type, party_id, date_from, date_to, page, page_size } */
export async function listAdjustments(params = {}) {
  const response = await axiosClient.get(ADJUSTMENTS_BASE, { params });
  return response.data;
}

/** @param {{party_type, party_id, adjustment_type, amount, reason, adjustment_date?, reference?, notes?}} payload */
export async function createAdjustment(payload) {
  const response = await axiosClient.post(ADJUSTMENTS_BASE, payload);
  return response.data;
}

export async function reverseAdjustment(id, reason = "") {
  const response = await axiosClient.post(`${ADJUSTMENTS_BASE}${id}/reverse/`, { reason });
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Printable Payment Receipt                                         */
/* ---------------------------------------------------------------- */

/**
 * @param {"khata-payment"|"sales-payment"|"purchase-payment"|"loan-repayment"} source
 * @param {string} paymentId
 */
export async function getPaymentReceipt(source, paymentId) {
  const response = await axiosClient.get(`/v1/khata/receipts/${source}/${paymentId}/`);
  return response.data;
}
