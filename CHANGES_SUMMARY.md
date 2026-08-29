# Shezad Enterprise ERP — User Profile + Password + Role/Permission Feature

This delivers what the spec asked for: **My Profile**, **Change Password**,
**User Management**, **Roles**, and **Owner-controlled Permission
Management** — built on top of your existing auth system, not a rebuild
of it.

## 1. What I found on inspection (as required before writing code)

Your `apps/accounts` app is already a mature, working system:

- Custom `User` model (login by `phone`), JWT auth (SimpleJWT), 2FA,
  trusted devices, active-session tracking, login history, step-up
  re-authentication for sensitive scopes.
- A full **Role → Permission → RolePermission → UserRole** system already
  existed — `RoleViewSet`, `PermissionViewSet`, `RolePermissionViewSet`,
  `UserRoleViewSet`, and a `UserViewSet` for basic user CRUD were already
  wired up and working.
- Frontend already had a `SettingsPage` (tabbed, permission-gated),
  `AuthContext` with `hasPermission()`/`hasRole()`, an `axiosClient` with
  token refresh, and a `UserMenu` component.

**The real gaps** were: no profile picture field, no self-service "change
password" endpoint, no "My Profile" page, and no "User & Access
Management" screen. Everything below fills exactly those gaps and reuses
your existing architecture — no authentication rebuild, no existing
endpoint's behavior changed for the worse.

**Security issues found and fixed along the way** (not originally asked
for, but they directly undermine "the OWNER must be able to control
permissions" and "backend must enforce this, not just hide buttons," so
I fixed them):

- A user could `PATCH` their own `organization` field via `UserViewSet`,
  which — since every other module scopes its queries off
  `request.user.organization_id` — would let them see another tenant's
  data entirely. Same bug existed on `Role` creation.
- `RolePermissionViewSet` and `UserRoleViewSet` didn't check that the
  `role`/`user` you referenced by ID actually belonged to your own
  organization — an admin could wire up another tenant's role.

All of this is covered by the Owner-protection tests described below.

## 2. Backend changes

| File | What changed |
|---|---|
| `apps/accounts/models.py` | Added `User.avatar` (ImageField) |
| `apps/accounts/migrations/0010_user_avatar.py` | New migration for the field above |
| `apps/accounts/serializers.py` | Added `MeUpdateSerializer`, `AdminUserUpdateSerializer`, `ChangePasswordSerializer`; locked down `UserSerializer`, `RoleSerializer`, `RolePermissionSerializer`, `UserRoleSerializer` against the tenant/self-escalation bugs above; added `avatar_url`/`is_owner` to the user representation |
| `apps/accounts/views.py` | `MeView` now supports `PATCH` (My Profile self-edit); new `ChangePasswordView`; Owner-protection logic added to `UserViewSet`, `RoleViewSet`, `RolePermissionViewSet`, `UserRoleViewSet` |
| `apps/accounts/urls.py` | Added `POST /api/accounts/change-password/` |

### New/changed endpoints

- `GET/PATCH /api/accounts/me/` — My Profile (self-edit: name, email,
  phone, avatar — never role/status/organization)
- `POST /api/accounts/change-password/` — current + new + confirm;
  revokes every other active session and rotates the current one onto a
  fresh token pair
- `POST/GET/PATCH/DELETE /api/accounts/users/` — user management
  (admin-only writes; anyone can still `GET` their own record)
- `GET/POST/PATCH/DELETE /api/accounts/roles/` — roles
- `GET /api/accounts/permissions/` — permission catalog (unchanged, read-only)
- `GET/POST/DELETE /api/accounts/role-permissions/` — the actual
  permission matrix (which codes a role has)
- `GET/POST/DELETE /api/accounts/user-roles/` — assigning a role to a user

### Owner protection (enforced server-side, in every view above, not just hidden in the UI)

- A non-Owner can never edit, disable, delete, or reassign the role of
  an Owner-held account.
- A non-Owner can never add/remove permissions on the Owner role, rename
  it, or delete it — even an Owner can't delete the Owner role itself.
- The last remaining Owner in an organization can never be de-role'd,
  even by another Owner — there's always at least one.
- A user can never delete their own account or edit their own
  `is_active`/role/organization through the self-service path.

I verified all of this by actually running the Django app in this
sandbox (SQLite, migrations applied cleanly, no changes needed) and
firing real HTTP requests through it — login, change password,
re-login with the new password, self-escalation attempts, Owner-editing
attempts, cross-tenant attempts — every case returned the expected
200/403/400. Migrations were also checked with
`makemigrations --check`: no drift.

## 3. Frontend changes

| File | What it is |
|---|---|
| `frontend/src/api/usersService.js` | **New.** API wrapper for profile, avatar, change-password, and all user/role/permission management endpoints |
| `frontend/src/features/profile/ProfilePage.jsx` + `.css` | **New.** My Profile page — avatar upload, editable info, Change Password section |
| `frontend/src/features/settings/UserAccessManagement.jsx` + `.css` | **New.** Users list (create/edit/disable/delete + assign role) and a Roles & Permissions matrix editor |
| `frontend/src/features/settings/SettingsPage.jsx` | Added a "User & Access Management" tab, shown only to people with `user.manage` |
| `frontend/src/components/common/UserMenu.jsx` + `.css` | Added "My Profile," "Change Password," and "User & Access Management" (permission-gated) menu items; shows the real avatar image when set |
| `frontend/src/context/AuthContext.jsx` | Added `refreshUserFromStorage()` so the header/sidebar update immediately after a profile edit |
| `frontend/src/App.jsx` | Added the `/profile` route |

**Note on the permission model:** your backend's permissions are
per-**Role**, not per-user. So "the Owner changes a user's permissions"
in this UI means either (a) reassigning which role a user holds, or (b)
editing that role's own permission set (which affects everyone with that
role) — both are exposed directly in **Roles & Permissions**, rather
than faking a per-user checkbox grid that wouldn't reflect what's
actually being saved.

I built the whole frontend with `npx vite build` (had to fix a broken
`@rollup/rollup-linux-x64-gnu` optional-dependency install in this
sandbox first) — it compiles clean, and I confirmed the new pages/strings
are actually present in the production bundle.

## 4. What I did NOT change

- No existing Sales/Purchases/Inventory/Khata/Employees/Reports logic.
- No existing user's data touched — the migration only adds a nullable
  field.
- No existing endpoint's URL or response shape changed in a
  backward-incompatible way; `UserSerializer`'s output only gained new
  fields (`avatar`, `avatar_url`, `is_owner`).

## 5. What you should still do before shipping

1. **Review the Owner-protection rules above against your actual org
   structure** — in particular, decide whether you want *any* non-Owner
   admin to ever hold `user.manage`/`role.manage` at all, since those
   codes are what let someone reach User & Access Management in the
   first place.
2. Run `python manage.py makemigrations --check` and `migrate` against
   your real Postgres database (I only validated against SQLite in this
   sandbox, since I have no access to your Postgres instance).
3. Manually test the avatar upload against your real media storage
   config (S3/local disk) — I validated the Django side but couldn't
   exercise real file storage in this sandbox.
4. Consider adding audit logging for the account actions listed in SRS
   Section 16 (user created/disabled, role/permission changed, password
   changed) — I didn't add this since it wasn't in your existing
   architecture and would need a design decision from you (a dedicated
   audit table vs. reusing `LoginHistory`-style logging).
