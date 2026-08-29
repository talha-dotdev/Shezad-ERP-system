import axiosClient from "./axiosClient.js";
import { setUser } from "./tokenStorage.js";

/**
 * User Profile + Password Management + Role/Permission System.
 *
 * Thin wrappers around apps.accounts' existing endpoints (UserViewSet,
 * RoleViewSet, PermissionViewSet, RolePermissionViewSet, UserRoleViewSet,
 * MeView, ChangePasswordView) — same axiosClient/error-envelope pattern
 * every other *Service.js file in this folder already follows (see
 * settingsService.js, customersService.js, etc.). No new conventions
 * introduced here.
 */

const AUTH_BASE = "/v1/auth/";

// ---------------------------------------------------------------------------
// My Profile
// ---------------------------------------------------------------------------

/** GET the signed-in user's own profile (full detail, including
 * permission_codes/roles) — richer than the `user` object already cached
 * from login, so the Profile page always shows fresh data. */
export async function getMyProfile() {
  const response = await axiosClient.get(`${AUTH_BASE}me/`);
  return response.data;
}

/**
 * PATCH the signed-in user's own profile: full_name, email, phone. Also
 * updates the cached user object in storage so the header/sidebar reflect
 * the change immediately without a full page reload.
 */
export async function updateMyProfile(payload) {
  const response = await axiosClient.patch(`${AUTH_BASE}me/`, payload);
  setUser(response.data);
  return response.data;
}

/** Uploads/replaces the signed-in user's own avatar. @param {File} file */
export async function updateMyAvatar(file) {
  const formData = new FormData();
  formData.append("avatar", file);
  // Same multipart pattern as settingsService.updateOrganizationLogo.
  const response = await axiosClient.patch(`${AUTH_BASE}me/`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  setUser(response.data);
  return response.data;
}

/**
 * Self-service "Change Password". On success the backend also rotates
 * this session onto a brand-new access/refresh pair (see
 * ChangePasswordView's docstring) and revokes every other active
 * session — the caller (ProfilePage) is responsible for persisting the
 * returned tokens via tokenStorage so the person stays signed in on
 * *this* device without interruption.
 */
export async function changePassword({ currentPassword, newPassword, newPasswordConfirm }) {
  const response = await axiosClient.post(`${AUTH_BASE}change-password/`, {
    current_password: currentPassword,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  });
  return response.data;
}

// ---------------------------------------------------------------------------
// User & Access Management — Users
// ---------------------------------------------------------------------------

export async function listUsers(params = {}) {
  const response = await axiosClient.get(`${AUTH_BASE}users/`, { params });
  // UserViewSet has pagination disabled (see its pagination_class
  // comment in views.py) — always a plain array. The Array.isArray
  // fallback below is defensive only, in case that ever changes.
  return Array.isArray(response.data) ? response.data : response.data.results;
}

export async function getUser(id) {
  const response = await axiosClient.get(`${AUTH_BASE}users/${id}/`);
  return response.data;
}

/** @param {{full_name, phone, email, password, is_active}} payload */
export async function createUser(payload) {
  const response = await axiosClient.post(`${AUTH_BASE}users/`, payload);
  return response.data;
}

/** Admin edit of another account: full_name, email, phone, is_active.
 * `config` (optional) is merged straight into the axios request —
 * used to attach `X-Owner-Verification-Token` when disabling a user
 * (Phase 9 — see useOwnerVerifiedAction.js). */
export async function updateUser(id, payload, config = {}) {
  const response = await axiosClient.patch(`${AUTH_BASE}users/${id}/`, payload, config);
  return response.data;
}

/** `config` (optional) is merged straight into the axios request — used
 * to attach `X-Owner-Verification-Token` (Phase 9 — deleting a user is
 * an Owner-Verified Sensitive Action). */
export async function deleteUser(id, config = {}) {
  await axiosClient.delete(`${AUTH_BASE}users/${id}/`, config);
}

// ---------------------------------------------------------------------------
// User & Access Management — Roles + Permission catalog
// ---------------------------------------------------------------------------

export async function listRoles() {
  const response = await axiosClient.get(`${AUTH_BASE}roles/`);
  return Array.isArray(response.data) ? response.data : response.data.results;
}

export async function createRole(name) {
  const response = await axiosClient.post(`${AUTH_BASE}roles/`, { name });
  return response.data;
}

export async function renameRole(id, name) {
  const response = await axiosClient.patch(`${AUTH_BASE}roles/${id}/`, { name });
  return response.data;
}

export async function deleteRole(id) {
  await axiosClient.delete(`${AUTH_BASE}roles/${id}/`);
}

/** Global, read-only catalog of every permission code the app knows
 * about (apps.accounts.models.Permission) — not org-scoped. Pagination
 * is disabled on this endpoint (see PermissionViewSet.pagination_class),
 * so this is always the full catalog in one response. */
export async function listPermissions() {
  const response = await axiosClient.get(`${AUTH_BASE}permissions/`);
  return Array.isArray(response.data) ? response.data : response.data.results;
}

/** Every RolePermission row for the org — pagination is disabled on this
 * endpoint (see RolePermissionViewSet.pagination_class) specifically so
 * the permission matrix always has the complete, accurate picture of
 * what each role currently has, not just an arbitrary first page. */
export async function listRolePermissions() {
  const response = await axiosClient.get(`${AUTH_BASE}role-permissions/`);
  return Array.isArray(response.data) ? response.data : response.data.results;
}

export async function grantRolePermission(roleId, permissionId) {
  const response = await axiosClient.post(`${AUTH_BASE}role-permissions/`, {
    role: roleId,
    permission: permissionId,
  });
  return response.data;
}

export async function revokeRolePermission(rolePermissionId) {
  await axiosClient.delete(`${AUTH_BASE}role-permissions/${rolePermissionId}/`);
}

// ---------------------------------------------------------------------------
// User & Access Management — assigning roles to users
// ---------------------------------------------------------------------------

/** Pagination is disabled on this endpoint (see
 * UserRoleViewSet.pagination_class) so every user's role assignment(s)
 * show up correctly in the Users table, not just the first 25. */
export async function listUserRoles() {
  const response = await axiosClient.get(`${AUTH_BASE}user-roles/`);
  return Array.isArray(response.data) ? response.data : response.data.results;
}

export async function assignUserRole(userId, roleId, config = {}) {
  const response = await axiosClient.post(
    `${AUTH_BASE}user-roles/`,
    { user: userId, role: roleId },
    config
  );
  return response.data;
}

/** `config` (optional) is merged straight into the axios request — used
 * to attach `X-Owner-Verification-Token` when the assignment being
 * removed is the Owner role (Phase 9). */
export async function unassignUserRole(userRoleId, config = {}) {
  await axiosClient.delete(`${AUTH_BASE}user-roles/${userRoleId}/`, config);
}
