import axiosClient from "./axiosClient.js";

/**
 * apps/core's endpoints (Organizations, Warehouses, Settings, Audit
 * Logs) live under "/v1/core/" (see config/urls.py).
 */
const WAREHOUSES_BASE = "/v1/core/warehouses/";

export async function listWarehouses(params = {}) {
  const response = await axiosClient.get(WAREHOUSES_BASE, { params });
  return response.data; // { count, next, previous, results }
}

/** @param {{name: string, address?: string, is_main?: boolean, is_active?: boolean}} payload */
export async function createWarehouse(payload) {
  const response = await axiosClient.post(WAREHOUSES_BASE, payload);
  return response.data;
}

export async function updateWarehouse(id, payload) {
  const response = await axiosClient.patch(`${WAREHOUSES_BASE}${id}/`, payload);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Audit Logs — read-only system-wide activity trail                 */
/* ---------------------------------------------------------------- */

const AUDIT_LOGS_BASE = "/v1/core/audit-logs/";

/**
 * Used by the main Dashboard's "Recent Activity" panel (integration
 * phase) — every module writes here as a side effect of its own
 * actions (apps.khata.services._write_audit and equivalents), so this
 * one endpoint surfaces activity across Sales/Purchases/Inventory/
 * Khata/Employees without the frontend needing a bespoke feed per
 * module.
 */
export async function listAuditLogs(params = {}) {
  const response = await axiosClient.get(AUDIT_LOGS_BASE, { params });
  return response.data; // { count, next, previous, results }
}
