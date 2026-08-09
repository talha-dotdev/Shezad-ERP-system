import axiosClient from "./axiosClient";

const SUPPLIERS_URL = "/v1/suppliers/";

export const suppliersService = {
  list: (params) => axiosClient.get(SUPPLIERS_URL, { params }),
  
  get: (id) => axiosClient.get(`${SUPPLIERS_URL}${id}/`),
  
  create: (data) => axiosClient.post(SUPPLIERS_URL, data),
  
  update: (id, data) => axiosClient.patch(`${SUPPLIERS_URL}${id}/`, data),
  
  delete: (id) => axiosClient.delete(`${SUPPLIERS_URL}${id}/`),
  
  restore: (id) => axiosClient.post(`${SUPPLIERS_URL}${id}/restore/`),
};