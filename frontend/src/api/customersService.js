import axiosClient from "./axiosClient.js";

/**
 * Customers module API calls. Authorization headers are attached
 * automatically by axiosClient's request interceptor (see
 * axiosClient.js) — no per-call header handling needed here anymore.
 */
const BASE = "/v1/customers/";

/**
 * @param {object} params - { search, ordering, customer_type, is_active,
 *   status, page, page_size }
 */
export async function listCustomers(params = {}) {
  const response = await axiosClient.get(BASE, { params });
  return response.data; // { count, total_pages, page, page_size, next, previous, results }
}

export async function getCustomer(id) {
  const response = await axiosClient.get(`${BASE}${id}/`);
  return response.data;
}

export async function createCustomer(payload) {
  const response = await axiosClient.post(BASE, payload);
  return response.data;
}

export async function updateCustomer(id, payload) {
  const response = await axiosClient.patch(`${BASE}${id}/`, payload);
  return response.data;
}

export async function archiveCustomer(id) {
  await axiosClient.delete(`${BASE}${id}/`);
}

export async function restoreCustomer(id) {
  const response = await axiosClient.post(`${BASE}${id}/restore/`, {});
  return response.data;
}
