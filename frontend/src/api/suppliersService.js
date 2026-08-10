import axiosClient from "./axiosClient.js";

/**
 * Suppliers module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js) — no per-call header handling needed here.
 *
 * IMPORTANT: apps/suppliers/urls.py registers FOUR separate routers
 * under the "api/v1/suppliers/" root mount (config/urls.py):
 *   /api/v1/suppliers/suppliers/            <- Supplier CRUD
 *   /api/v1/suppliers/material-categories/  <- MaterialCategory CRUD
 *   /api/v1/suppliers/supplier-categories/  <- SupplierCategory CRUD
 *   /api/v1/suppliers/supplier-documents/   <- SupplierDocument CRUD
 * A previous version of this file called plain "/v1/suppliers/", which
 * hits the DRF router's root listing view instead of the Supplier list
 * endpoint — that response has no `.results` key, which is what caused
 * the "Cannot read properties of undefined (reading 'length')" crash in
 * SuppliersListPage. Every path below now matches urls.py exactly.
 */
const SUPPLIERS_BASE = "/v1/suppliers/suppliers/";
const MATERIAL_CATEGORIES_BASE = "/v1/suppliers/material-categories/";
const SUPPLIER_CATEGORIES_BASE = "/v1/suppliers/supplier-categories/";
const SUPPLIER_DOCUMENTS_BASE = "/v1/suppliers/supplier-documents/";

/* ---------------------------------------------------------------- */
/* Suppliers                                                         */
/* ---------------------------------------------------------------- */

/**
 * @param {object} params - { search, ordering, status, category, material,
 *   city, min_rating, credit_exceeded, page, page_size }
 */
export async function listSuppliers(params = {}) {
  const response = await axiosClient.get(SUPPLIERS_BASE, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getSupplier(id) {
  const response = await axiosClient.get(`${SUPPLIERS_BASE}${id}/`);
  return response.data;
}

export async function createSupplier(payload) {
  const response = await axiosClient.post(SUPPLIERS_BASE, payload);
  return response.data;
}

export async function updateSupplier(id, payload) {
  const response = await axiosClient.patch(`${SUPPLIERS_BASE}${id}/`, payload);
  return response.data;
}

/** Soft delete (archive) — mirrors Customers' archiveCustomer. */
export async function archiveSupplier(id) {
  await axiosClient.delete(`${SUPPLIERS_BASE}${id}/`);
}

export async function restoreSupplier(id) {
  const response = await axiosClient.post(`${SUPPLIERS_BASE}${id}/restore/`, {});
  return response.data;
}

export async function blockSupplier(id, reason) {
  const response = await axiosClient.post(`${SUPPLIERS_BASE}${id}/block/`, { reason });
  return response.data;
}

export async function unblockSupplier(id) {
  const response = await axiosClient.post(`${SUPPLIERS_BASE}${id}/unblock/`, {});
  return response.data;
}

export async function getSupplierStats() {
  const response = await axiosClient.get(`${SUPPLIERS_BASE}stats/`);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Supplier Categories                                               */
/* ---------------------------------------------------------------- */

export async function listSupplierCategories(params = {}) {
  const response = await axiosClient.get(SUPPLIER_CATEGORIES_BASE, { params });
  return response.data;
}

export async function createSupplierCategory(payload) {
  const response = await axiosClient.post(SUPPLIER_CATEGORIES_BASE, payload);
  return response.data;
}

export async function updateSupplierCategory(id, payload) {
  const response = await axiosClient.patch(`${SUPPLIER_CATEGORIES_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteSupplierCategory(id) {
  await axiosClient.delete(`${SUPPLIER_CATEGORIES_BASE}${id}/`);
}

/* ---------------------------------------------------------------- */
/* Material Categories                                               */
/* ---------------------------------------------------------------- */

export async function listMaterialCategories(params = {}) {
  const response = await axiosClient.get(MATERIAL_CATEGORIES_BASE, { params });
  return response.data;
}

export async function createMaterialCategory(payload) {
  const response = await axiosClient.post(MATERIAL_CATEGORIES_BASE, payload);
  return response.data;
}

export async function updateMaterialCategory(id, payload) {
  const response = await axiosClient.patch(`${MATERIAL_CATEGORIES_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteMaterialCategory(id) {
  await axiosClient.delete(`${MATERIAL_CATEGORIES_BASE}${id}/`);
}

/* ---------------------------------------------------------------- */
/* Supplier Documents                                                */
/* ---------------------------------------------------------------- */

export async function listSupplierDocuments(supplierId) {
  const response = await axiosClient.get(SUPPLIER_DOCUMENTS_BASE, {
    params: { supplier: supplierId },
  });
  return response.data;
}

/** payload must be a FormData instance (file upload). */
export async function uploadSupplierDocument(payload) {
  const response = await axiosClient.post(SUPPLIER_DOCUMENTS_BASE, payload, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function deleteSupplierDocument(id) {
  await axiosClient.delete(`${SUPPLIER_DOCUMENTS_BASE}${id}/`);
}

export async function verifySupplierDocument(id) {
  const response = await axiosClient.post(`${SUPPLIER_DOCUMENTS_BASE}${id}/verify/`, {});
  return response.data;
}
