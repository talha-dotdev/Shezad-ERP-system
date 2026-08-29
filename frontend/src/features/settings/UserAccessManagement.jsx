import { useCallback, useEffect, useMemo, useState } from "react";
import * as usersService from "../../api/usersService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import Modal from "../../components/common/Modal.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import "./UserAccessManagement.css";

// Phase 9 — Owner-Verified Sensitive Actions. These four strings must
// match the keys registered in apps/accounts/sensitive_actions.py
// exactly — they're what the backend's OwnerActionRequestView/
// OwnerActionVerifyView bind the emailed code to.
const SENSITIVE_ACTIONS = {
  DELETE_USER: "user.delete",
  DISABLE_USER: "user.disable",
  CHANGE_USER_ROLE: "user.change_role",
  PROMOTE_TO_OWNER: "user.promote_owner",
};

function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return value;
  }
}

function getInitials(fullName) {
  if (!fullName) return "U";
  return fullName
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");
}

// Groups a flat permission-code catalog ("sales.create", "sales.view", ...)
// into MODULE > [action] rows for the matrix, using each module's known
// action order where we have one, so common actions (View/Create/Edit/
// Delete) always land in the same column across every module rather than
// however they happened to come back from the API.
const MODULE_LABELS = {
  dashboard: "Dashboard",
  sales: "Sales",
  purchases: "Purchases",
  purchase: "Purchases",
  inventory: "Inventory",
  customers: "Customers",
  customer: "Customers",
  suppliers: "Suppliers",
  supplier: "Suppliers",
  employees: "Employees",
  employee: "Employees",
  khata: "Khata",
  reports: "Reports",
  settings: "Settings",
  security: "Security",
  user: "User Management",
  role: "Role Management",
  session: "Sessions",
};

const ACTION_ORDER = ["view", "create", "edit", "update", "delete", "export", "print", "manage"];

function moduleLabel(prefix) {
  return MODULE_LABELS[prefix] || prefix.charAt(0).toUpperCase() + prefix.slice(1);
}

function actionLabel(action) {
  return action.charAt(0).toUpperCase() + action.slice(1).replace(/_/g, " ");
}

function groupPermissions(permissions) {
  const groups = new Map();
  for (const permission of permissions) {
    const [prefix, ...rest] = permission.code.split(".");
    const action = rest.join(".") || permission.code;
    if (!groups.has(prefix)) groups.set(prefix, []);
    groups.get(prefix).push({ ...permission, action });
  }
  for (const list of groups.values()) {
    list.sort((a, b) => {
      const ai = ACTION_ORDER.indexOf(a.action);
      const bi = ACTION_ORDER.indexOf(b.action);
      if (ai === -1 && bi === -1) return a.action.localeCompare(b.action);
      if (ai === -1) return 1;
      if (bi === -1) return -1;
      return ai - bi;
    });
  }
  return [...groups.entries()]
    .sort(([a], [b]) => moduleLabel(a).localeCompare(moduleLabel(b)))
    .map(([prefix, list]) => ({ prefix, label: moduleLabel(prefix), permissions: list }));
}

const EMPTY_USER_FORM = { full_name: "", phone: "", email: "", password: "", is_active: true };

/**
 * Settings > User & Access Management (SRS Sections 3–7, 12–15). Two
 * views: **Users** (list/create/edit/disable accounts, assign each one a
 * role) and **Roles & Permissions** (the actual permission-matrix editor
 * — since this backend's permission model is Role-based, not per-user,
 * "changing a user's permissions" here means either switching their
 * role or editing that role's own permission set, both exposed directly
 * rather than faked as a per-user checkbox grid that wouldn't reflect
 * what's really being saved).
 *
 * Every write here still goes through the backend's own authorization
 * and Owner-protection checks (UserViewSet / RoleViewSet /
 * RolePermissionViewSet / UserRoleViewSet) — this page only hides
 * actions the current person can't perform for a cleaner UI, it isn't
 * what actually enforces any of it (SRS Section 8/18).
 */
export default function UserAccessManagement() {
  const { user: currentUser, hasPermission } = useAuth();
  const { showToast } = useToast();

  const [view, setView] = useState("users"); // "users" | "roles"

  const [users, setUsers] = useState([]);
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [rolePermissions, setRolePermissions] = useState([]);
  const [userRoles, setUserRoles] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const canManageUsers = hasPermission ? hasPermission("user.manage") : true;
  const canManageRoles = hasPermission ? hasPermission("role.manage") : true;

  const loadAll = useCallback(async () => {
    setIsLoading(true);
    setLoadError("");
    try {
      const [usersData, rolesData, permissionsData, rolePermissionsData, userRolesData] =
        await Promise.all([
          usersService.listUsers(),
          usersService.listRoles(),
          usersService.listPermissions(),
          usersService.listRolePermissions(),
          usersService.listUserRoles(),
        ]);
      setUsers(usersData);
      setRoles(rolesData);
      setPermissions(permissionsData);
      setRolePermissions(rolePermissionsData);
      setUserRoles(userRolesData);
    } catch (error) {
      setLoadError(getApiErrorMessage(error, "Couldn't load User & Access Management."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const roleByUserId = useMemo(() => {
    const map = new Map();
    for (const ur of userRoles) {
      if (!map.has(ur.user)) map.set(ur.user, []);
      map.get(ur.user).push(ur);
    }
    return map;
  }, [userRoles]);

  const roleNameById = useMemo(() => new Map(roles.map((r) => [r.id, r.name])), [roles]);
  const permissionCodeById = useMemo(
    () => new Map(permissions.map((p) => [p.id, p.code])),
    [permissions]
  );

  const permissionGroups = useMemo(() => groupPermissions(permissions), [permissions]);

  if (isLoading) {
    return <div className="uam__loading">Loading User & Access Management…</div>;
  }
  if (loadError) {
    return <div className="uam__error">{loadError}</div>;
  }

  return (
    <div className="uam">
      <div className="uam__tabs">
        <button
          type="button"
          className={`uam__tab ${view === "users" ? "uam__tab--active" : ""}`}
          onClick={() => setView("users")}
        >
          Users
        </button>
        <button
          type="button"
          className={`uam__tab ${view === "roles" ? "uam__tab--active" : ""}`}
          onClick={() => setView("roles")}
        >
          Roles &amp; Permissions
        </button>
      </div>

      {view === "users" ? (
        <UsersView
          users={users}
          roles={roles}
          roleByUserId={roleByUserId}
          roleNameById={roleNameById}
          currentUser={currentUser}
          canManageUsers={canManageUsers}
          onReload={loadAll}
          showToast={showToast}
        />
      ) : (
        <RolesView
          roles={roles}
          permissionGroups={permissionGroups}
          rolePermissions={rolePermissions}
          permissionCodeById={permissionCodeById}
          canManageRoles={canManageRoles}
          onReload={loadAll}
          showToast={showToast}
        />
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Users view
// ---------------------------------------------------------------------------

function UsersView({ users, roles, roleByUserId, roleNameById, currentUser, canManageUsers, onReload, showToast }) {
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [pendingDelete, setPendingDelete] = useState(null);
  const [busyUserId, setBusyUserId] = useState(null);
  const ownerVerification = useOwnerVerifiedAction();

  async function handleToggleActive(targetUser) {
    setBusyUserId(targetUser.id);
    try {
      const isDisabling = targetUser.is_active;
      if (isDisabling) {
        // Phase 9 — "Disable a user account" is an Owner-Verified
        // Sensitive Action; useOwnerVerifiedAction transparently shows
        // OwnerVerificationDialog and retries with the verification
        // token if the backend comes back asking for one.
        await ownerVerification.run(
          SENSITIVE_ACTIONS.DISABLE_USER,
          targetUser.id,
          `disable ${targetUser.full_name}'s account`,
          (config) => usersService.updateUser(targetUser.id, { is_active: false }, config)
        );
      } else {
        await usersService.updateUser(targetUser.id, { is_active: true });
      }
      showToast?.(targetUser.is_active ? "User disabled." : "User activated.");
      onReload();
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't update that user's status."), {
        variant: "error",
      });
    } finally {
      setBusyUserId(null);
    }
  }

  async function handleDelete() {
    if (!pendingDelete) return;
    setBusyUserId(pendingDelete.id);
    try {
      // Phase 9 — "Delete a user account".
      await ownerVerification.run(
        SENSITIVE_ACTIONS.DELETE_USER,
        pendingDelete.id,
        `delete ${pendingDelete.full_name}'s account`,
        (config) => usersService.deleteUser(pendingDelete.id, config)
      );
      showToast?.("User removed.");
      setPendingDelete(null);
      onReload();
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't remove that user."), { variant: "error" });
    } finally {
      setBusyUserId(null);
    }
  }

  return (
    <div className="uam-card">
      <div className="uam-card__header">
        <div>
          <h2>Users</h2>
          <p>Everyone with access to this ERP, and the role each one holds.</p>
        </div>
        {canManageUsers && (
          <button type="button" className="btn btn--primary" onClick={() => setIsCreateOpen(true)}>
            + Create User
          </button>
        )}
      </div>

      <div className="uam-table__wrap">
        <table className="uam-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Username</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Last Login</th>
              <th>Created</th>
              {canManageUsers && <th aria-label="Actions" />}
            </tr>
          </thead>
          <tbody>
            {users.map((u) => {
              const userRoleRows = roleByUserId.get(u.id) || [];
              const isOwner = u.is_owner;
              const isSelf = u.id === currentUser?.id;
              return (
                <tr key={u.id}>
                  <td>
                    <div className="uam-table__identity">
                      {u.avatar_url ? (
                        <img src={u.avatar_url} alt="" className="uam-table__avatar" />
                      ) : (
                        <span className="uam-table__avatar uam-table__avatar--fallback">
                          {getInitials(u.full_name)}
                        </span>
                      )}
                      <span>
                        {u.full_name}
                        {isSelf && <span className="uam-table__you"> (you)</span>}
                      </span>
                    </div>
                  </td>
                  <td>{u.phone}</td>
                  <td>{u.email || "—"}</td>
                  <td>
                    {userRoleRows.length ? (
                      userRoleRows.map((ur) => (
                        <span key={ur.id} className="uam-chip">
                          {roleNameById.get(ur.role) || "Unknown role"}
                        </span>
                      ))
                    ) : (
                      <span className="uam-table__muted">No role</span>
                    )}
                  </td>
                  <td>
                    <span
                      className={`uam-status ${u.is_active ? "uam-status--active" : "uam-status--inactive"}`}
                    >
                      {u.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td>{formatDateTime(u.last_login_at)}</td>
                  <td>{formatDateTime(u.created_at)}</td>
                  {canManageUsers && (
                    <td>
                      <div className="uam-table__actions">
                        <button
                          type="button"
                          className="uam-link-btn"
                          onClick={() => setEditingUser(u)}
                        >
                          Edit
                        </button>
                        {!isOwner && !isSelf && (
                          <>
                            <button
                              type="button"
                              className="uam-link-btn"
                              disabled={busyUserId === u.id}
                              onClick={() => handleToggleActive(u)}
                            >
                              {u.is_active ? "Disable" : "Activate"}
                            </button>
                            <button
                              type="button"
                              className="uam-link-btn uam-link-btn--danger"
                              disabled={busyUserId === u.id}
                              onClick={() => setPendingDelete(u)}
                            >
                              Delete
                            </button>
                          </>
                        )}
                        {isOwner && <span className="uam-table__muted">Owner protected</span>}
                      </div>
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <CreateUserModal
        open={isCreateOpen}
        roles={roles}
        onClose={() => setIsCreateOpen(false)}
        onCreated={() => {
          setIsCreateOpen(false);
          onReload();
        }}
        showToast={showToast}
      />

      <EditUserModal
        user={editingUser}
        roles={roles}
        roleNameById={roleNameById}
        currentRoleRows={editingUser ? roleByUserId.get(editingUser.id) || [] : []}
        onClose={() => setEditingUser(null)}
        onSaved={() => {
          setEditingUser(null);
          onReload();
        }}
        showToast={showToast}
        runOwnerVerifiedAction={ownerVerification.run}
      />

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Remove this user?"
        message={
          pendingDelete
            ? `${pendingDelete.full_name} will lose access immediately. Their past sales, purchases, and other historical records are kept.`
            : ""
        }
        confirmLabel="Remove User"
        tone="danger"
        onConfirm={handleDelete}
        onCancel={() => setPendingDelete(null)}
      />

      <OwnerVerificationDialog
        open={Boolean(ownerVerification.pending)}
        action={ownerVerification.pending?.action}
        targetId={ownerVerification.pending?.targetId}
        label={ownerVerification.pending?.label}
        onVerified={ownerVerification.handleVerified}
        onCancel={ownerVerification.cancel}
      />
    </div>
  );
}

function CreateUserModal({ open, roles, onClose, onCreated, showToast }) {
  const [form, setForm] = useState(EMPTY_USER_FORM);
  const [roleId, setRoleId] = useState("");
  const [errors, setErrors] = useState(null);
  const [isSaving, setIsSaving] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  useEffect(() => {
    if (open) {
      setForm(EMPTY_USER_FORM);
      setRoleId("");
      setErrors(null);
    }
  }, [open]);

  async function handleSubmit(event) {
    event.preventDefault();
    setErrors(null);
    setIsSaving(true);
    try {
      const created = await usersService.createUser(form);
      if (roleId) {
        try {
          await usersService.assignUserRole(created.id, roleId);
        } catch (error) {
          showToast?.(getApiErrorMessage(error, "User created, but the role couldn't be assigned."), {
            variant: "error",
          });
        }
      }
      showToast?.("User created.");
      onCreated();
    } catch (error) {
      setErrors(getApiFieldErrors(error));
      showToast?.(getApiErrorMessage(error, "Couldn't create that user."), { variant: "error" });
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <Modal open={open} title="Create User" onClose={onClose}>
      <form className="uam-form" onSubmit={handleSubmit}>
        <label className="uam-form__field">
          <span>Full Name</span>
          <input
            type="text"
            value={form.full_name}
            onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
            required
          />
          {errors?.full_name && <span className="uam-form__error">{errors.full_name[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Phone (used to sign in)</span>
          <input
            type="text"
            value={form.phone}
            onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
            required
          />
          {errors?.phone && <span className="uam-form__error">{errors.phone[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Email</span>
          <input
            type="email"
            value={form.email}
            onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
          />
          {errors?.email && <span className="uam-form__error">{errors.email[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Password</span>
          <div className="password-input">
            <input
              type={showPassword ? "text" : "password"}
              value={form.password}
              onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
              autoComplete="new-password"
              required
            />
            <button
              type="button"
              className="password-input__toggle"
              onClick={() => setShowPassword((s) => !s)}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
          {errors?.password && <span className="uam-form__error">{errors.password[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Role</span>
          <select value={roleId} onChange={(e) => setRoleId(e.target.value)}>
            <option value="">No role (assign later)</option>
            {roles.map((role) => (
              <option key={role.id} value={role.id}>
                {role.name}
              </option>
            ))}
          </select>
        </label>
        <label className="uam-form__checkbox">
          <input
            type="checkbox"
            checked={form.is_active}
            onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
          />
          <span>Active — can sign in immediately</span>
        </label>

        <div className="uam-form__actions">
          <button type="button" className="btn btn--secondary" onClick={onClose} disabled={isSaving}>
            Cancel
          </button>
          <button type="submit" className="btn btn--primary" disabled={isSaving}>
            {isSaving ? "Creating…" : "Create User"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function EditUserModal({ user, roles, roleNameById, currentRoleRows, onClose, onSaved, showToast, runOwnerVerifiedAction }) {
  const [form, setForm] = useState({ full_name: "", email: "", phone: "", is_active: true });
  const [roleId, setRoleId] = useState("");
  const [errors, setErrors] = useState(null);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || "",
        email: user.email || "",
        phone: user.phone || "",
        is_active: user.is_active,
      });
      setRoleId(currentRoleRows[0]?.role?.id || currentRoleRows[0]?.role || "");
      setErrors(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  if (!user) return null;

  async function handleSubmit(event) {
    event.preventDefault();
    setErrors(null);
    setIsSaving(true);
    try {
      // Phase 9 — only "disabling" (flipping is_active true -> false) is
      // an Owner-Verified Sensitive Action; ordinary profile edits
      // (name/email/phone) go through unaffected.
      const isDisabling = user.is_active && form.is_active === false;
      if (isDisabling) {
        await runOwnerVerifiedAction(
          SENSITIVE_ACTIONS.DISABLE_USER,
          user.id,
          `disable ${user.full_name}'s account`,
          (config) => usersService.updateUser(user.id, form, config)
        );
      } else {
        await usersService.updateUser(user.id, form);
      }

      const existingRow = currentRoleRows[0];
      const existingRoleId = existingRow ? existingRow.role?.id || existingRow.role : null;
      if (roleId !== (existingRoleId || "")) {
        const existingRoleName = existingRoleId ? roleNameById?.get(existingRoleId) : null;
        const nextRoleName = roleId ? roleNameById?.get(roleId) : null;

        if (existingRow) {
          if (existingRoleName === "Owner") {
            // Phase 9 — "Change administrator role" (removing Owner-level
            // access from an account).
            await runOwnerVerifiedAction(
              SENSITIVE_ACTIONS.CHANGE_USER_ROLE,
              user.id,
              `remove ${user.full_name}'s Owner role`,
              (config) => usersService.unassignUserRole(existingRow.id, config)
            );
          } else {
            await usersService.unassignUserRole(existingRow.id);
          }
        }
        if (roleId) {
          if (nextRoleName === "Owner") {
            // Phase 9 — "Promote a user to administrator".
            await runOwnerVerifiedAction(
              SENSITIVE_ACTIONS.PROMOTE_TO_OWNER,
              user.id,
              `grant ${user.full_name} the Owner role`,
              (config) => usersService.assignUserRole(user.id, roleId, config)
            );
          } else {
            await usersService.assignUserRole(user.id, roleId);
          }
        }
      }

      showToast?.("User updated.");
      onSaved();
    } catch (error) {
      setErrors(getApiFieldErrors(error));
      showToast?.(getApiErrorMessage(error, "Couldn't update that user."), { variant: "error" });
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <Modal open={Boolean(user)} title={`Edit ${user.full_name}`} onClose={onClose}>
      <form className="uam-form" onSubmit={handleSubmit}>
        <label className="uam-form__field">
          <span>Full Name</span>
          <input
            type="text"
            value={form.full_name}
            onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
            required
          />
          {errors?.full_name && <span className="uam-form__error">{errors.full_name[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Phone</span>
          <input
            type="text"
            value={form.phone}
            onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
            required
          />
          {errors?.phone && <span className="uam-form__error">{errors.phone[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Email</span>
          <input
            type="email"
            value={form.email}
            onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
          />
          {errors?.email && <span className="uam-form__error">{errors.email[0]}</span>}
        </label>
        <label className="uam-form__field">
          <span>Role</span>
          <select value={roleId} onChange={(e) => setRoleId(e.target.value)} disabled={user.is_owner}>
            <option value="">No role</option>
            {roles.map((role) => (
              <option key={role.id} value={role.id}>
                {role.name}
              </option>
            ))}
          </select>
          {user.is_owner && (
            <span className="uam-form__hint">The Owner's role can't be changed here.</span>
          )}
        </label>
        <label className="uam-form__checkbox">
          <input
            type="checkbox"
            checked={form.is_active}
            disabled={user.is_owner}
            onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
          />
          <span>Active — can sign in</span>
        </label>

        <div className="uam-form__actions">
          <button type="button" className="btn btn--secondary" onClick={onClose} disabled={isSaving}>
            Cancel
          </button>
          <button type="submit" className="btn btn--primary" disabled={isSaving}>
            {isSaving ? "Saving…" : "Save Changes"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

// ---------------------------------------------------------------------------
// Roles & Permissions view
// ---------------------------------------------------------------------------

function RolesView({ roles, permissionGroups, rolePermissions, permissionCodeById, canManageRoles, onReload, showToast }) {
  const [selectedRoleId, setSelectedRoleId] = useState(roles[0]?.id || "");
  const [isCreatingRole, setIsCreatingRole] = useState(false);
  const [newRoleName, setNewRoleName] = useState("");
  const [pendingDeleteRole, setPendingDeleteRole] = useState(null);
  const [checkedCodes, setCheckedCodes] = useState(new Set());
  const [isSaving, setIsSaving] = useState(false);
  const [isCreatingRoleBusy, setIsCreatingRoleBusy] = useState(false);

  useEffect(() => {
    if (!selectedRoleId && roles.length) setSelectedRoleId(roles[0].id);
  }, [roles, selectedRoleId]);

  const selectedRole = roles.find((r) => r.id === selectedRoleId) || null;

  const rolePermissionRowsForRole = useMemo(() => {
    if (!selectedRoleId) return [];
    return rolePermissions.filter((rp) => rp.role === selectedRoleId);
  }, [rolePermissions, selectedRoleId]);

  useEffect(() => {
    const codes = new Set(
      rolePermissionRowsForRole
        .map((rp) => permissionCodeById.get(rp.permission))
        .filter(Boolean)
    );
    setCheckedCodes(codes);
  }, [rolePermissionRowsForRole, permissionCodeById]);

  const isOwnerRole = selectedRole?.name === "Owner";
  const canEditThisRole = canManageRoles && !isOwnerRole;

  function toggleCode(code) {
    if (!canEditThisRole) return;
    setCheckedCodes((prev) => {
      const next = new Set(prev);
      if (next.has(code)) next.delete(code);
      else next.add(code);
      return next;
    });
  }

  function toggleAllInGroup(group, checked) {
    if (!canEditThisRole) return;
    setCheckedCodes((prev) => {
      const next = new Set(prev);
      for (const p of group.permissions) {
        if (checked) next.add(p.code);
        else next.delete(p.code);
      }
      return next;
    });
  }

  async function handleSavePermissions() {
    if (!selectedRole) return;
    setIsSaving(true);
    try {
      const currentByCode = new Map(
        rolePermissionRowsForRole.map((rp) => [permissionCodeById.get(rp.permission), rp])
      );
      const allPermissionsByCode = new Map(
        permissionGroups.flatMap((g) => g.permissions).map((p) => [p.code, p])
      );

      const toAdd = [...checkedCodes].filter((code) => !currentByCode.has(code));
      const toRemove = [...currentByCode.keys()].filter((code) => !checkedCodes.has(code));

      await Promise.all([
        ...toAdd.map((code) =>
          usersService.grantRolePermission(selectedRole.id, allPermissionsByCode.get(code)?.id)
        ),
        ...toRemove.map((code) => usersService.revokeRolePermission(currentByCode.get(code).id)),
      ]);

      showToast?.("Permissions updated.");
      onReload();
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't save permissions."), { variant: "error" });
    } finally {
      setIsSaving(false);
    }
  }

  async function handleCreateRole(event) {
    event.preventDefault();
    if (!newRoleName.trim()) return;
    setIsCreatingRoleBusy(true);
    try {
      const created = await usersService.createRole(newRoleName.trim());
      setNewRoleName("");
      setIsCreatingRole(false);
      showToast?.("Role created.");
      onReload();
      setSelectedRoleId(created.id);
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't create that role."), { variant: "error" });
    } finally {
      setIsCreatingRoleBusy(false);
    }
  }

  async function handleDeleteRole() {
    if (!pendingDeleteRole) return;
    try {
      await usersService.deleteRole(pendingDeleteRole.id);
      showToast?.("Role deleted.");
      setPendingDeleteRole(null);
      setSelectedRoleId("");
      onReload();
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't delete that role."), { variant: "error" });
      setPendingDeleteRole(null);
    }
  }

  return (
    <div className="uam-roles">
      <div className="uam-card uam-roles__sidebar">
        <div className="uam-card__header uam-card__header--compact">
          <h2>Roles</h2>
          {canManageRoles && (
            <button
              type="button"
              className="uam-link-btn"
              onClick={() => setIsCreatingRole((s) => !s)}
            >
              + New Role
            </button>
          )}
        </div>

        {isCreatingRole && (
          <form className="uam-roles__new-role" onSubmit={handleCreateRole}>
            <input
              type="text"
              placeholder="Role name"
              value={newRoleName}
              onChange={(e) => setNewRoleName(e.target.value)}
              autoFocus
            />
            <button type="submit" className="btn btn--primary btn--sm" disabled={isCreatingRoleBusy}>
              Add
            </button>
          </form>
        )}

        <ul className="uam-roles__list">
          {roles.map((role) => (
            <li key={role.id}>
              <button
                type="button"
                className={`uam-roles__item ${role.id === selectedRoleId ? "uam-roles__item--active" : ""}`}
                onClick={() => setSelectedRoleId(role.id)}
              >
                {role.name}
                {role.is_system_default && <span className="uam-chip uam-chip--system">System</span>}
              </button>
            </li>
          ))}
        </ul>
      </div>

      <div className="uam-card uam-roles__matrix">
        {!selectedRole ? (
          <p className="uam-table__muted" style={{ padding: 24 }}>
            Select a role to view its permissions.
          </p>
        ) : (
          <>
            <div className="uam-card__header">
              <div>
                <h2>{selectedRole.name}</h2>
                <p>
                  {isOwnerRole
                    ? "The Owner role always has full access and can only be changed by another Owner-level account."
                    : "Choose exactly what this role can see and do across the ERP."}
                </p>
              </div>
              {canManageRoles && !isOwnerRole && !selectedRole.is_system_default && (
                <button
                  type="button"
                  className="uam-link-btn uam-link-btn--danger"
                  onClick={() => setPendingDeleteRole(selectedRole)}
                >
                  Delete Role
                </button>
              )}
            </div>

            <div className="uam-matrix">
              {permissionGroups.map((group) => {
                const allChecked = group.permissions.every((p) => checkedCodes.has(p.code));
                return (
                  <div key={group.prefix} className="uam-matrix__group">
                    <div className="uam-matrix__group-header">
                      <label className="uam-matrix__group-toggle">
                        <input
                          type="checkbox"
                          checked={allChecked}
                          disabled={!canEditThisRole}
                          onChange={(e) => toggleAllInGroup(group, e.target.checked)}
                        />
                        <span>{group.label}</span>
                      </label>
                    </div>
                    <div className="uam-matrix__actions">
                      {group.permissions.map((permission) => (
                        <label key={permission.code} className="uam-matrix__action">
                          <input
                            type="checkbox"
                            checked={checkedCodes.has(permission.code)}
                            disabled={!canEditThisRole}
                            onChange={() => toggleCode(permission.code)}
                          />
                          <span>{actionLabel(permission.action)}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>

            {canEditThisRole && (
              <div className="uam-form__actions" style={{ padding: "0 24px 24px" }}>
                <button
                  type="button"
                  className="btn btn--primary"
                  onClick={handleSavePermissions}
                  disabled={isSaving}
                >
                  {isSaving ? "Saving…" : "Save Permissions"}
                </button>
              </div>
            )}
          </>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(pendingDeleteRole)}
        title="Delete this role?"
        message={
          pendingDeleteRole
            ? `"${pendingDeleteRole.name}" will be permanently removed. This only works if no user currently holds it.`
            : ""
        }
        confirmLabel="Delete Role"
        tone="danger"
        onConfirm={handleDeleteRole}
        onCancel={() => setPendingDeleteRole(null)}
      />
    </div>
  );
}
