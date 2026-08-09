import axiosClient from "./axiosClient.js";

/**
 * Phase 8 — Login History. Talks to
 * apps.accounts.views.LoginHistoryListView (GET /v1/auth/login-history/),
 * which returns the shared paginated envelope (see
 * apps.core.pagination.StandardResultsPagination): {count, total_pages,
 * page, page_size, next, previous, results}.
 */

/**
 * @param {Object} options
 * @param {number} [options.page]
 * @param {"true"|"false"} [options.successful] - filter to only
 *   successful or only failed attempts; omit for both.
 * @param {string} [options.userId] - view someone else's history
 *   instead of your own (requires the security.login_history.view_others
 *   permission — see backend view docstring).
 */
export async function listLoginHistory({ page, successful, userId } = {}) {
  const params = {};
  if (page) params.page = page;
  if (successful !== undefined) params.successful = successful;
  if (userId) params.user_id = userId;

  const response = await axiosClient.get("/v1/auth/login-history/", { params });
  return response.data;
}
