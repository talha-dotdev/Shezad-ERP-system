import axiosClient from "./axiosClient.js";

/**
 * Employees module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js) — no per-call header handling needed here, same
 * pattern as customersService.js / suppliersService.js.
 *
 * apps/employees/urls.py registers five routers under the
 * "api/v1/employees/" root mount (config/urls.py):
 *   /api/v1/employees/employees/            <- Employee CRUD
 *   /api/v1/employees/departments/          <- Department CRUD
 *   /api/v1/employees/designations/         <- Designation CRUD
 *   /api/v1/employees/employee-documents/   <- EmployeeDocument CRUD
 *   /api/v1/employees/attendance/           <- Attendance CRUD + today-summary/history-stats
 */
const EMPLOYEES_BASE = "/v1/employees/employees/";
const DEPARTMENTS_BASE = "/v1/employees/departments/";
const DESIGNATIONS_BASE = "/v1/employees/designations/";
const DOCUMENTS_BASE = "/v1/employees/employee-documents/";
const ATTENDANCE_BASE = "/v1/employees/attendance/";
const ADVANCES_BASE = "/v1/employees/advances/";
const LEDGER_ENTRIES_BASE = "/v1/employees/ledger-entries/";

/* ---------------------------------------------------------------- */
/* Employees                                                         */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { search, ordering, department, designation,
 *   status, employment_type, archived, payment_frequency, has_advance,
 *   page, page_size }
 */
export async function listEmployees(params = {}) {
  const response = await axiosClient.get(EMPLOYEES_BASE, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getEmployee(id) {
  const response = await axiosClient.get(`${EMPLOYEES_BASE}${id}/`);
  return response.data;
}

/**
 * `payload.photo` may be a File (new upload), a string (unchanged/existing
 * URL — stripped before sending, since re-posting a URL as multipart
 * would fail), or absent. Only when it's a real File do we build a
 * FormData body and use the `Content-Type: undefined` trick documented in
 * suppliersService.js's uploadSupplierDocument — otherwise this is a
 * plain JSON request like every other module's create/update.
 */
function buildEmployeePayload(payload) {
  const hasFile = payload.photo instanceof File;
  if (!hasFile) {
    const { photo, ...rest } = payload;
    return { body: rest, isMultipart: false };
  }
  const formData = new FormData();
  Object.entries(payload).forEach(([key, value]) => {
    if (value === null || value === undefined || value === "") return;
    formData.append(key, value);
  });
  return { body: formData, isMultipart: true };
}

export async function createEmployee(payload) {
  const { body, isMultipart } = buildEmployeePayload(payload);
  const response = await axiosClient.post(EMPLOYEES_BASE, body, {
    headers: isMultipart ? { "Content-Type": undefined } : undefined,
  });
  return response.data;
}

export async function updateEmployee(id, payload) {
  const { body, isMultipart } = buildEmployeePayload(payload);
  const response = await axiosClient.patch(`${EMPLOYEES_BASE}${id}/`, body, {
    headers: isMultipart ? { "Content-Type": undefined } : undefined,
  });
  return response.data;
}

/** Soft delete (archive) — mirrors Customers'/Suppliers' archive calls. */
export async function archiveEmployee(id) {
  await axiosClient.delete(`${EMPLOYEES_BASE}${id}/`);
}

export async function restoreEmployee(id) {
  const response = await axiosClient.post(`${EMPLOYEES_BASE}${id}/restore/`, {});
  return response.data;
}

export async function getEmployeeRecentAttendance(id) {
  const response = await axiosClient.get(`${EMPLOYEES_BASE}${id}/recent_attendance/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Departments                                                       */
/* ---------------------------------------------------------------- */

export async function listDepartments(params = {}) {
  const response = await axiosClient.get(DEPARTMENTS_BASE, { params });
  return response.data;
}

export async function createDepartment(payload) {
  const response = await axiosClient.post(DEPARTMENTS_BASE, payload);
  return response.data;
}

export async function updateDepartment(id, payload) {
  const response = await axiosClient.patch(`${DEPARTMENTS_BASE}${id}/`, payload);
  return response.data;
}

/** Deactivates rather than deletes — see Department model docstring. */
export async function deactivateDepartment(id) {
  await axiosClient.delete(`${DEPARTMENTS_BASE}${id}/`);
}

/* ---------------------------------------------------------------- */
/* Designations                                                      */
/* ---------------------------------------------------------------- */

export async function listDesignations(params = {}) {
  const response = await axiosClient.get(DESIGNATIONS_BASE, { params });
  return response.data;
}

export async function createDesignation(payload) {
  const response = await axiosClient.post(DESIGNATIONS_BASE, payload);
  return response.data;
}

export async function updateDesignation(id, payload) {
  const response = await axiosClient.patch(`${DESIGNATIONS_BASE}${id}/`, payload);
  return response.data;
}

export async function deactivateDesignation(id) {
  await axiosClient.delete(`${DESIGNATIONS_BASE}${id}/`);
}

/* ---------------------------------------------------------------- */
/* Employee Documents                                                */
/* ---------------------------------------------------------------- */

export async function listEmployeeDocuments(employeeId) {
  const response = await axiosClient.get(DOCUMENTS_BASE, { params: { employee: employeeId } });
  return response.data;
}

/** payload must be a FormData instance — same Content-Type: undefined
 * trick as uploadSupplierDocument (see suppliersService.js). */
export async function uploadEmployeeDocument(payload) {
  const response = await axiosClient.post(DOCUMENTS_BASE, payload, {
    headers: { "Content-Type": undefined },
  });
  return response.data;
}

export async function deleteEmployeeDocument(id) {
  await axiosClient.delete(`${DOCUMENTS_BASE}${id}/`);
}

/* ---------------------------------------------------------------- */
/* Attendance                                                        */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { employee, date, date_after, date_before,
 *   status, department, search, ordering, page, page_size }
 */
export async function listAttendance(params = {}) {
  const response = await axiosClient.get(ATTENDANCE_BASE, { params });
  return response.data;
}

export async function createAttendance(payload) {
  const response = await axiosClient.post(ATTENDANCE_BASE, payload);
  return response.data;
}

export async function updateAttendance(id, payload) {
  const response = await axiosClient.patch(`${ATTENDANCE_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteAttendance(id) {
  await axiosClient.delete(`${ATTENDANCE_BASE}${id}/`);
}

/** Backs the Attendance dashboard — today's (or ?date=) per-employee
 * check-in/out + status, plus summary counts. */
export async function getTodaySummary(date) {
  const response = await axiosClient.get(`${ATTENDANCE_BASE}today-summary/`, {
    params: date ? { date } : {},
  });
  return response.data;
}

/** Backs Attendance History's "Days present / late / absent / half days /
 * leave days" summary for one employee over a date range. */
export async function getHistoryStats(employeeId, params = {}) {
  const response = await axiosClient.get(`${ATTENDANCE_BASE}history-stats/`, {
    params: { employee: employeeId, ...params },
  });
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Salary / Employee Khata                                           */
/* ---------------------------------------------------------------- */

/** Employee Khata detail page: payment arrangement + balances +
 * paginated ledger. Accepts the same filters as listLedgerEntries. */
export async function getEmployeeKhata(employeeId, params = {}) {
  const response = await axiosClient.get(`${EMPLOYEES_BASE}${employeeId}/khata/`, { params });
  return response.data; // { employee, advances, entries: { count, next, previous, results } }
}

/**
 * @param {object} params - { employee, entry_type, direction,
 *   payment_method, date_after, date_before, search, ordering, page, page_size }
 */
export async function listLedgerEntries(params = {}) {
  const response = await axiosClient.get(LEDGER_ENTRIES_BASE, { params });
  return response.data;
}

export async function getSalaryDashboard() {
  const response = await axiosClient.get(`${LEDGER_ENTRIES_BASE}dashboard/`);
  return response.data;
}

/** Earning accrual / bonus / overtime / other earning (a CREDIT). */
export async function recordEmployeeCredit(payload) {
  const response = await axiosClient.post(`${LEDGER_ENTRIES_BASE}record_credit/`, payload);
  return response.data;
}

/** Salary/wage payout, fine, deduction, other payment (a DEBIT) —
 * optionally settling outstanding advances in the same call. */
export async function recordEmployeePayment(payload) {
  const response = await axiosClient.post(`${LEDGER_ENTRIES_BASE}record_payment/`, payload);
  return response.data;
}

export async function cancelLedgerEntry(id, reason = "") {
  const response = await axiosClient.post(`${LEDGER_ENTRIES_BASE}${id}/cancel/`, { reason });
  return response.data;
}

export async function getPaymentReceipt(id) {
  const response = await axiosClient.get(`${LEDGER_ENTRIES_BASE}${id}/receipt/`);
  return response.data;
}

/**
 * @param {object} params - { employee, status, date_after, date_before, page, page_size }
 */
export async function listAdvances(params = {}) {
  const response = await axiosClient.get(ADVANCES_BASE, { params });
  return response.data;
}

export async function recordAdvance(payload) {
  const response = await axiosClient.post(`${ADVANCES_BASE}record/`, payload);
  return response.data;
}

export async function cancelAdvance(id, reason = "") {
  const response = await axiosClient.post(`${ADVANCES_BASE}${id}/cancel/`, { reason });
  return response.data;
}
