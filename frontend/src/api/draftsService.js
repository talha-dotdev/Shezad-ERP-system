import axiosClient from "./axiosClient.js";

/**
 * Pre-handover fix (Problem 4 — "Automatic Draft System").
 *
 * apps/drafts/urls.py registers one router at "api/v1/drafts/"
 * (config/urls.py) backed by apps.drafts.views.DraftViewSet — a single,
 * generic, module-agnostic autosave slot every long form in the ERP
 * shares. Forms don't usually call these functions directly — see
 * ../hooks/useDraftAutosave.js, which wraps them with debouncing and a
 * create-then-reuse-the-same-id lifecycle. This file exists mainly so
 * that hook (and DraftsPanel.jsx, for the "Drafts (2)" list UI) have a
 * single, typed place to import from.
 */
const DRAFTS_BASE = "/v1/drafts/";

/** @param {{module: string, form_type: string}} params */
export async function listDrafts(params) {
  const response = await axiosClient.get(DRAFTS_BASE, { params });
  return response.data;
}

/** @param {{module: string, form_type: string, record_id?: string, title: string, data: object}} payload */
export async function createDraft(payload) {
  const response = await axiosClient.post(DRAFTS_BASE, payload);
  return response.data;
}

/** @param {{title?: string, data?: object}} payload */
export async function updateDraft(id, payload) {
  const response = await axiosClient.patch(`${DRAFTS_BASE}${id}/`, payload);
  return response.data;
}

export async function deleteDraft(id) {
  await axiosClient.delete(`${DRAFTS_BASE}${id}/`);
}
