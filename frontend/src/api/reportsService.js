import axiosClient from "./axiosClient.js";

/**
 * Reports module API calls.
 *
 * apps/reports/urls.py registers these under the "api/v1/reports/" root
 * mount (config/urls.py):
 *   /api/v1/reports/business-overview/
 *   /api/v1/reports/sales/
 *   /api/v1/reports/purchases/
 *   /api/v1/reports/inventory/
 *   /api/v1/reports/inventory/stock-movement/
 *   /api/v1/reports/employees/
 *   /api/v1/reports/khata/
 *   /api/v1/reports/payments/
 *   /api/v1/reports/returns-adjustments/
 *   /api/v1/reports/statements/customer/{id}/
 *   /api/v1/reports/statements/supplier/{id}/
 *   /api/v1/reports/statements/employee/{id}/
 *
 * Every endpoint returns plain JSON by default, and a real generated
 * file (PDF/Excel/CSV) when called with `?export=pdf|xlsx|csv` — see
 * downloadReport() below, which handles that as a blob download rather
 * than JSON.
 */
const BASE = "/v1/reports/";

// Used only to build showSaveFilePicker()'s file-type filter below —
// purely cosmetic (it's what shows in the Save dialog's "Save as type"
// dropdown), doesn't affect what's actually written to disk.
const EXPORT_FILE_TYPES = {
  pdf: { description: "PDF Document", mime: "application/pdf" },
  xlsx: {
    description: "Excel Workbook",
    mime: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  },
  csv: { description: "CSV File", mime: "text/csv" },
};

function cleanParams(params = {}) {
  const out = {};
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") out[key] = value;
  });
  return out;
}

async function getReport(path, params) {
  const response = await axiosClient.get(`${BASE}${path}`, { params: cleanParams(params) });
  return response.data;
}

/**
 * Downloads a report as a real file (PDF/Excel/CSV).
 *
 * On Chromium-based browsers (Chrome, Edge, Brave, Opera), this opens
 * the browser's native "Save As" dialog via the File System Access API
 * — the person picks exactly which folder to save into and can rename
 * the file right there, the same experience as downloading from most
 * other sites. This is deliberately NOT the plain `<a download>` trick
 * (still used as the fallback below): a `download` link always saves
 * straight to the browser's default Downloads folder with no prompt at
 * all, regardless of the browser's own "ask where to save" setting —
 * asking via showSaveFilePicker() sidesteps that entirely rather than
 * depending on it.
 *
 * Firefox and Safari don't implement the File System Access API yet, so
 * on those two this still falls back to the direct-download link — a
 * website has no way to open a native Save dialog there. On those
 * browsers, the person can still get a "where to save" prompt every
 * time from the browser's own settings instead (Firefox: Settings >
 * General > Downloads > "Always ask you where to save files"; Safari:
 * Settings > General > File download location > "Ask for each
 * download").
 *
 * Reads the server-supplied filename from Content-Disposition when
 * present (used as the suggested/default name in the Save dialog —
 * still fully editable there), falling back to a sensible default.
 * `format` is one of "pdf" | "xlsx" | "csv".
 */
export async function downloadReport(path, params, format) {
  const response = await axiosClient.get(`${BASE}${path}`, {
    params: cleanParams({ ...params, export: format }),
    responseType: "blob",
  });

  const disposition = response.headers?.["content-disposition"] || "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match ? match[1] : `report.${format}`;

  if (typeof window.showSaveFilePicker === "function") {
    const fileType = EXPORT_FILE_TYPES[format];
    try {
      const handle = await window.showSaveFilePicker({
        suggestedName: filename,
        types: fileType
          ? [{ description: fileType.description, accept: { [fileType.mime]: [`.${format}`] } }]
          : undefined,
      });
      const writable = await handle.createWritable();
      await writable.write(response.data);
      await writable.close();
      return;
    } catch (error) {
      if (error?.name === "AbortError") {
        // Person hit Cancel in the Save dialog — they explicitly chose
        // not to save it, so stop here rather than silently falling
        // back to a download they didn't ask for.
        return;
      }
      // Any other failure (permission denied, activation expired
      // because the report took a while to generate, etc.) — fall
      // through to the plain download below so they still get the file.
    }
  }

  const blobUrl = window.URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}

export function getOrganizationInfo() {
  return getReport("org-info/");
}

/* ---------------------------------------------------------------- */
/* Business Overview                                                 */
/* ---------------------------------------------------------------- */

export function getBusinessOverview(params) {
  return getReport("business-overview/", params);
}
export function downloadBusinessOverview(params, format) {
  return downloadReport("business-overview/", params, format);
}

/* ---------------------------------------------------------------- */
/* Sales Report                                                      */
/* ---------------------------------------------------------------- */

export function getSalesReport(params) {
  return getReport("sales/", params);
}
export function downloadSalesReport(params, format) {
  return downloadReport("sales/", params, format);
}

/* ---------------------------------------------------------------- */
/* Purchase Report                                                   */
/* ---------------------------------------------------------------- */

export function getPurchaseReport(params) {
  return getReport("purchases/", params);
}
export function downloadPurchaseReport(params, format) {
  return downloadReport("purchases/", params, format);
}

/* ---------------------------------------------------------------- */
/* Inventory Report                                                  */
/* ---------------------------------------------------------------- */

export function getInventoryReport(params) {
  return getReport("inventory/", params);
}
export function downloadInventoryReport(params, format) {
  return downloadReport("inventory/", params, format);
}
export function getStockMovementReport(params) {
  return getReport("inventory/stock-movement/", params);
}
export function downloadStockMovementReport(params, format) {
  return downloadReport("inventory/stock-movement/", params, format);
}

/* ---------------------------------------------------------------- */
/* Employee Report                                                   */
/* ---------------------------------------------------------------- */

export function getEmployeeReport(params) {
  return getReport("employees/", params);
}
export function downloadEmployeeReport(params, format) {
  return downloadReport("employees/", params, format);
}

/* ---------------------------------------------------------------- */
/* Khata Report                                                      */
/* ---------------------------------------------------------------- */

export function getKhataReport(params) {
  return getReport("khata/", params);
}
export function downloadKhataReport(params, format) {
  return downloadReport("khata/", params, format);
}

/* ---------------------------------------------------------------- */
/* Payment Report                                                    */
/* ---------------------------------------------------------------- */

export function getPaymentReport(params) {
  return getReport("payments/", params);
}
export function downloadPaymentReport(params, format) {
  return downloadReport("payments/", params, format);
}

/* ---------------------------------------------------------------- */
/* Returns & Adjustments Report                                      */
/* ---------------------------------------------------------------- */

export function getReturnsAdjustmentsReport(params) {
  return getReport("returns-adjustments/", params);
}
export function downloadReturnsAdjustmentsReport(params, format) {
  return downloadReport("returns-adjustments/", params, format);
}

/* ---------------------------------------------------------------- */
/* Statements (Customer / Supplier / Employee)                       */
/* ---------------------------------------------------------------- */

export function getCustomerStatementReport(customerId, params) {
  return getReport(`statements/customer/${customerId}/`, params);
}
export function downloadCustomerStatementReport(customerId, params, format) {
  return downloadReport(`statements/customer/${customerId}/`, params, format);
}

export function getSupplierStatementReport(supplierId, params) {
  return getReport(`statements/supplier/${supplierId}/`, params);
}
export function downloadSupplierStatementReport(supplierId, params, format) {
  return downloadReport(`statements/supplier/${supplierId}/`, params, format);
}

export function getEmployeeStatementReport(employeeId, params) {
  return getReport(`statements/employee/${employeeId}/`, params);
}
export function downloadEmployeeStatementReport(employeeId, params, format) {
  return downloadReport(`statements/employee/${employeeId}/`, params, format);
}
