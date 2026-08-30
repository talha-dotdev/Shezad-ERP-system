# Shezad Enterprise ERP — Consolidated Project Documentation

> One organized reference, merged from: MERGE_REPORT.md, CHANGES_SUMMARY.md,
> FIX_EXPLANATION.md, HANDOVER_REPORT.md, INSTALL.md, INTEGRATION_REPORT.md,
> README.md, SETTINGS_MODULE_REPORT.md.
> Grouped by module/topic instead of by delivery date, so related work sits
> together.

---

## Table of Contents

1. [Sales & Purchases Modules](#1-sales--purchases-modules)
2. [Accounts, Profile & Roles/Permissions](#2-accounts-profile--rolespermissions)
3. [Settings Module](#3-settings-module)
4. [Reports Module](#4-reports-module)
5. [Dashboard Integration](#5-dashboard-integration)
6. [Pricing, Inventory & Unit Conversion Fixes](#6-pricing-inventory--unit-conversion-fixes)
7. [Known Issues / Action Items Checklist](#7-known-issues--action-items-checklist)

---

## 1. Sales & Purchases Modules

Source: `README.md` (Purchases — initial delivery), `MERGE_REPORT.md` (Sales +
Purchases integration and all subsequent update batches).

### 1.1 Initial Purchases Module Delivery

**New files**
```
apps/purchases/__init__.py, apps.py, models.py, admin.py, services.py,
serializers.py, views.py, urls.py, tests.py
apps/purchases/migrations/__init__.py, 0001_initial.py,
  0002_seed_permissions.py, 0003_backfill_role_permissions.py

frontend/src/api/purchasesService.js
frontend/src/features/purchases/PurchasesListPage.jsx / .css
frontend/src/features/purchases/PurchaseFormPage.jsx / .css
frontend/src/features/purchases/PurchaseDetailPage.jsx / .css
frontend/src/features/purchases/PurchaseDashboardPage.jsx / .css
```

**Modified files**
| File | Change |
|---|---|
| `apps/inventory/services.py` | Added `return_stock()` only |
| `apps/accounts/roles.py` | Added `purchase.*` codes to `DEFAULT_ROLE_PERMISSIONS` |
| `config/settings.py` | Added `apps.purchases` to `LOCAL_APPS` |
| `config/urls.py` | Mounted `apps.purchases.urls` at `/api/v1/purchases/` |
| `frontend/src/App.jsx` | 5 new routes (`/purchases`, `/purchases/dashboard`, `/purchases/new`, `/purchases/:id`, `/purchases/:id/edit`) |
| `frontend/src/components/layout/Sidebar.jsx` | Gated "Purchases" nav on `purchase.view` |

**Setup order:** copy files → `makemigrations purchases --check --dry-run` →
`migrate` → `check` → `test apps.purchases` → click-through test (dashboard,
create/order/receive purchase, payment, return, supplier bill, print invoice).

**Known limitations at initial delivery**
- Never actually executed (no Django/Vite access in that sandbox) — only
  `py_compile` / `@babel/parser` syntax checks.
- No standalone Receiving/Returns list pages — consolidated into modals on
  the Purchase Detail page (design call, flagged for review).
- "Print Invoice" uses browser print-to-PDF, no server-generated PDF.
- Supplier-payable is recognized in full on the **first** goods receipt
  against a PO, not proportionally per partial receipt.

### 1.2 Merging Sales + Purchases Into One Codebase

Both modules were built independently and needed reconciling before they
could coexist.

**Conflicts found & resolved**

| # | Conflict | Resolution |
|---|---|---|
| 1a | `apps/inventory/services.py::return_stock()` defined twice with opposite logic (Sales = increase stock, Purchases = decrease stock) | Split into `return_stock_from_customer()` and `return_stock_to_supplier()` |
| 1b | `apps/accounts/roles.py` — both modules added their own permission codes to `DEFAULT_ROLE_PERMISSIONS` | Merged by union per role |
| 1c | `apps/customers/serializers.py` — only Sales touched it (`_current_balance()`) | Carried over as-is from Sales |
| 1d | `config/settings.py` / `config/urls.py` — complementary, non-overlapping edits | Merged onto the Employees module's baseline (last known-good state) |
| 1e | `App.jsx` / `Sidebar.jsx` | Same approach — Employees' copies used as baseline, Sales/Purchases routes spliced in |

**Verified as non-conflicting:** model class names, URL prefixes/router
basenames, permission code namespaces, migration chains (independent, no
shared-head conflicts), and every inventory service function except
`return_stock` (byte-identical between both modules' copies).

**⚠️ Reconcile before installing (flagged in original report, §9):**
- Merged `roles.py` is missing `employee.*` / `attendance.*` codes (Employees
  was integrated separately) — must fold back in.
- `apps/customers/serializers.py`, `config/settings.py`, `config/urls.py`,
  `App.jsx`, `Sidebar.jsx` should be diffed against your live project before
  overwriting.

### 1.3 Update Batches (in order shipped)

**Purchases fixes batch 1**
- `PurchaseDetailPage.jsx`: date picker (defaults to today) on Receive/
  Payment/Return modals; strips blank date fields before sending (DRF
  rejects `""` on `DateField`).
- `PurchaseFormPage.jsx` / `.css`: unit dropdown per line item; "+ New
  Supplier" inline-create modal.
- ⚠️ Needs confirmation: `createSupplier` must exist in
  `frontend/src/api/suppliersService.js`.

**Sales module v2 (full refresh) + Purchases fixes batch 2**

*Sales v2:*
- Walk-in customer support — `SalesOrder.customer` nullable, new
  `walk_in_customer_name` / `walk_in_customer_phone` fields. Migration
  `0004_walk_in_customer.py`.
- Unit conversion on stock movement via new `convert_to_item_unit()`.
- New Sales Dashboard, Sales Returns list page, `SalesTabs.jsx`, dialog
  components (`DeliveryDialog`, `PaymentDialog`, `ReturnDialog`).
- Routing restructure: `/sales` → Dashboard; orders moved under
  `/sales/orders/*`; returns at `/sales/returns`.
- Standing conflict re-applied: `return_stock` → `return_stock_from_customer`.
- ⚠️ New migration dependency to verify against your live `customers` app
  migration history (`0006_rename_customers_org_category_idx_...`).

*Purchases batch 2:*
- **Real bug fix:** `_recognize_payable` was checking "is this the first
  receipt?" *after* creating the current receipt row, so the check always
  returned false — the supplier payable was never being recognized. Fixed
  by checking before row creation.
- `PurchaseDetailPage.jsx`: payment field pre-fills with outstanding
  balance + "Pay Full Balance" button.
- `PurchaseDashboardPage.jsx`: added "Total Returns Value" and "Net
  Purchase Value" cards.

**Purchases fixes batch 3**
- `PurchaseReturn` gains `deduction_amount` and `transport_charges`;
  `total_return_amount` becomes the **net** figure; new computed property
  `gross_return_value`.
- `create_purchase_return()` validates both new fields are non-negative and
  don't exceed the gross return value.
- Purchase Dashboard now returns payment-status breakdown, top 5 suppliers,
  top 5 items (parity with Sales dashboard).
- New frontend: `PurchaseDashboardPage.css`, `PurchaseReturnsListPage.jsx`/
  `.css`, `PurchaseTabs.jsx`/`.css`.
- ⚠️ **Migration renumbering:** shipped as `0004_purchasereturn_deductions.py`
  but your project already had its own local `0004` (an index-rename
  migration). Renamed to **`0005_purchasereturn_deductions.py`**, re-pointed
  dependency at your actual `0004`. Only add this one new file — don't
  overwrite your whole `migrations/` folder.

**Dashboard fix + Returns table fix**
- `outstanding_supplier_payable` was summing every supplier's balance
  including negative ones (credits owed to you). Fixed: floor each
  supplier's contribution at 0 before summing.
- Re-added "Total Return Amount" stat card.
- `PurchaseReturnsListPage.css`: fixed table layout (`table-layout: fixed`)
  so the Reason column wraps properly.

**Supplier code crash fix** (outside Sales/Purchases scope)
- `Supplier.supplier_code` was required + manually typed with no UI field to
  satisfy it, and a legacy non-conforming code could crash the sequential
  number generator for **every future supplier creation**.
- Fixed: auto-generates sequentially (`SUP-0001`, ...) like `Customer` codes,
  using `select_for_update()`; number-finding filters in Python so malformed
  legacy codes are skipped, not fatal.

**Sales module v3 (refunds, deductions, return-proof photos)**
- Refunds on returns: `process_sales_return()` takes optional
  `refund_amount`/`refund_method`, recorded as a `SalesPayment` with
  `is_refund=True`.
- Deductions on returns: new `deduction_amount`/`deduction_notes` on
  `SalesReturn`.
- Return-proof photos: `SalesDocument` gets `sales_return` link + a
  `return_proof` document type.
- New migration `0005_refunds_and_return_documents.py` (drops in cleanly).
- Frontend: new `ProcessReturnDialog.jsx`; `processSalesReturn()` signature
  changed from `(id, warehouse)` to `(id, payload)`.
- Standing fix re-applied: `return_stock` → `return_stock_from_customer`.

**Sales module v4 (fully-returned sales no longer show as unpaid)**
- **Bug:** a 100%-returned sale still showed as Unpaid/Partially Paid/
  Overdue and counted toward Outstanding Balance, because `amount_due` was
  measured against the original `grand_total`.
- **Fix:** new `SalesOrder.RETURNED` status; migration
  `0006_returned_payment_status.py`. `recalculate_payment_state()` now
  measures `amount_due` against an **active total** (`grand_total` minus
  returned value, prorated per line). `process_sales_return()` now always
  recalculates payment state, not just when a refund happened.
- Dashboard and status badges updated to include the new "Returned" bucket;
  redundant duplicate "Returned" badge suppressed.

**Walk-in supplier fix**
- **Bug:** "+ New Supplier" (labeled "Walk-in") called `createSupplier()`
  with no distinguishing flag — every walk-in became a permanent Supplier
  row, cluttering the directory.
- **Fix:** new `Supplier.is_walk_in` flag (default `False`). Writable only
  on create, read-only on edit. `SupplierViewSet.get_queryset()` excludes
  `is_walk_in=True` from the list view (still fetchable directly by ID).
- ⚠️ First time `apps/suppliers/serializers.py`/`views.py` were seen in this
  workstream — no baseline to diff against.
- ⚠️ Migration `0004_supplier_is_walk_in.py` dependency on
  `suppliers.0003_alter_supplier_supplier_code` is a best guess — confirm
  with `python manage.py showmigrations suppliers`.

### 1.4 Install Commands (Sales + Purchases merge)

```bash
# Sales — safe to copy wholesale
cp -r <merged>/apps/sales apps/sales

# Purchases — DO NOT copy the whole folder; your local migrations/
# has a machine-local migration not present in this zip
cp <merged>/apps/purchases/models.py apps/purchases/models.py
cp <merged>/apps/purchases/serializers.py apps/purchases/serializers.py
cp <merged>/apps/purchases/services.py apps/purchases/services.py
cp <merged>/apps/purchases/views.py apps/purchases/views.py
cp <merged>/apps/purchases/admin.py apps/purchases/admin.py
cp <merged>/apps/purchases/migrations/0005_purchasereturn_deductions.py apps/purchases/migrations/0005_purchasereturn_deductions.py

# Shared files — DIFF FIRST
cp <merged>/apps/inventory/services.py apps/inventory/services.py
cp <merged>/apps/accounts/roles.py apps/accounts/roles.py       # reconcile employee.* codes first!
cp <merged>/apps/customers/serializers.py apps/customers/serializers.py
cp <merged>/config/settings.py config/settings.py               # reconcile against live copy first!
cp <merged>/config/urls.py config/urls.py

# Frontend
cp <merged>/frontend/src/App.jsx frontend/src/App.jsx           # reconcile against live copy first!
cp <merged>/frontend/src/components/layout/Sidebar.jsx frontend/src/components/layout/Sidebar.jsx
cp <merged>/frontend/src/components/common/Modal.jsx frontend/src/components/common/Modal.jsx
cp <merged>/frontend/src/components/common/Modal.css frontend/src/components/common/Modal.css
cp <merged>/frontend/src/api/axiosClient.js frontend/src/api/axiosClient.js
cp <merged>/frontend/src/api/salesService.js frontend/src/api/salesService.js
cp <merged>/frontend/src/api/purchasesService.js frontend/src/api/purchasesService.js
cp -r <merged>/frontend/src/features/sales frontend/src/features/sales
cp -r <merged>/frontend/src/features/purchases frontend/src/features/purchases

# Verify
python manage.py check
python manage.py makemigrations --check
python manage.py showmigrations apps.sales apps.purchases
python manage.py migrate
```

No destructive commands (`flush`, `migrate --fake`, `git reset --hard`, DB
drops) were run or suggested at any point.

---

## 2. Accounts, Profile & Roles/Permissions

Source: `CHANGES_SUMMARY.md`.

### 2.1 What existed already
- Custom `User` model (login by phone), JWT auth (SimpleJWT), 2FA, trusted
  devices, session tracking, login history, step-up re-auth.
- Full Role → Permission → RolePermission → UserRole system, already wired
  up (`RoleViewSet`, `PermissionViewSet`, `RolePermissionViewSet`,
  `UserRoleViewSet`, `UserViewSet`).
- Frontend `SettingsPage`, `AuthContext.hasPermission()/hasRole()`,
  `axiosClient` with token refresh, `UserMenu`.

### 2.2 The real gaps filled
No profile picture field, no self-service change-password endpoint, no
"My Profile" page, no "User & Access Management" screen.

### 2.3 Security issues found and fixed along the way
- A user could `PATCH` their own `organization` field via `UserViewSet` —
  since every module scopes queries off `request.user.organization_id`,
  this could expose another tenant's data. Same bug existed on `Role`
  creation.
- `RolePermissionViewSet` / `UserRoleViewSet` didn't verify the referenced
  `role`/`user` actually belonged to the caller's own organization.

### 2.4 Backend changes

| File | Change |
|---|---|
| `apps/accounts/models.py` | Added `User.avatar` (ImageField) |
| `apps/accounts/migrations/0010_user_avatar.py` | New migration |
| `apps/accounts/serializers.py` | New `MeUpdateSerializer`, `AdminUserUpdateSerializer`, `ChangePasswordSerializer`; locked down tenant/self-escalation bugs; added `avatar_url`/`is_owner` |
| `apps/accounts/views.py` | `MeView` supports `PATCH`; new `ChangePasswordView`; Owner-protection logic added across 4 viewsets |
| `apps/accounts/urls.py` | Added `POST /api/accounts/change-password/` |

**New/changed endpoints**
- `GET/PATCH /api/accounts/me/` — My Profile (name, email, phone, avatar —
  never role/status/organization)
- `POST /api/accounts/change-password/` — revokes all other sessions,
  rotates current session onto a fresh token pair
- `POST/GET/PATCH/DELETE /api/accounts/users/`
- `GET/POST/PATCH/DELETE /api/accounts/roles/`
- `GET /api/accounts/permissions/` (read-only catalog)
- `GET/POST/DELETE /api/accounts/role-permissions/`
- `GET/POST/DELETE /api/accounts/user-roles/`

**Owner protection (server-side, not just hidden UI)**
- A non-Owner can never edit/disable/delete/reassign an Owner-held account.
- A non-Owner can never modify, rename, or delete the Owner role — not even
  another Owner can delete the Owner role itself.
- The last remaining Owner in an org can never be de-roled.
- A user can never edit their own `is_active`/role/organization or delete
  their own account via the self-service path.

### 2.5 Frontend changes

| File | Purpose |
|---|---|
| `frontend/src/api/usersService.js` | New — profile, avatar, change-password, user/role/permission management |
| `frontend/src/features/profile/ProfilePage.jsx` + `.css` | New — My Profile page |
| `frontend/src/features/settings/UserAccessManagement.jsx` + `.css` | New — Users list + Roles & Permissions matrix editor |
| `SettingsPage.jsx` | New "User & Access Management" tab, gated on `user.manage` |
| `UserMenu.jsx` + `.css` | New menu items, real avatar image |
| `AuthContext.jsx` | New `refreshUserFromStorage()` |
| `App.jsx` | New `/profile` route |

**Note on permission model:** permissions are per-**Role**, not per-user.
"Owner changes a user's permissions" means either reassigning a user's role
or editing that role's permission set — exposed directly in Roles &
Permissions rather than a fake per-user checkbox grid.

### 2.6 What was NOT changed
No existing Sales/Purchases/Inventory/Khata/Employees/Reports logic touched;
no existing user data touched (migration only adds a nullable field); no
backward-incompatible response shape changes.

### 2.7 Before shipping
1. Review Owner-protection rules against your actual org structure.
2. Run `makemigrations --check` + `migrate` against real Postgres (only
   validated against SQLite).
3. Manually test avatar upload against real media storage (S3/local).
4. Consider audit logging for account actions (user created/disabled, role/
   permission changed, password changed) — not added, needs a design
   decision (dedicated audit table vs. reusing `LoginHistory`-style
   logging).

---

## 3. Settings Module

Source: `SETTINGS_MODULE_REPORT.md`.

### 3.1 Files created
**Backend:** `apps/core/migrations/0004_organization_logo.py`,
`apps/core/settings_registry.py` (single source of truth for every
configurable key).
**Frontend:** `settingsService.js`, `SettingsPage.jsx`/`.css`,
`useDocumentFooterText.js` (shared footer-text resolver, used by 3
components).

### 3.2 Files modified
**Backend:** `core/models.py` (`Organization.logo`), `core/serializers.py`
(exposes `address`/`phone`/`email`/`logo`/`logo_url`), `core/permissions.py`
(new `IsOwnerSettingsOrReadOnly`), `core/views.py` (permission change +
step-up scope; new `SettingsSummaryView`), `core/urls.py`; numbering
call-sites in `sales/models.py` (3), `purchases/models.py` (3),
`khata/services.py` (4) now read prefixes from Settings instead of literals;
`reports/exporters.py` + `reports/views.py` accept/resolve `footer_text`.

**Frontend:** `axiosClient.js` (settings step-up scope), `Sidebar.jsx`
(gated on `security.owner_settings`), `App.jsx` (`/settings` route +
`SettingsStepUpGuard`), plus 3 components switched to the shared footer
hook, and `ItemFormPage.jsx`/`EmployeeFormPage.jsx` pre-fill defaults from
Settings on **new** records only.

### 3.3 Settings registry — keys created

| Key | Default | Category |
|---|---|---|
| `sales.numbering_prefix` | `SAL` | sales |
| `sales.delivery_numbering_prefix` | `DEL` | sales |
| `sales.return_numbering_prefix` | `SR` | sales |
| `sales.default_payment_method` | `cash` | financial |
| `purchases.numbering_prefix` | `PUR` | purchases |
| `purchases.receipt_numbering_prefix` | `GR` | purchases |
| `purchases.return_numbering_prefix` | `PRET` | purchases |
| `purchases.default_payment_method` | `cash` | financial |
| `khata.payment_numbering_prefix` | `PAY` | khata |
| `khata.adjustment_numbering_prefix` | `ADJ` | khata |
| `khata.loan_numbering_prefix` | `LN` | khata |
| `inventory.default_reorder_level` | `null` | inventory |
| `employees.default_payment_frequency` | `daily` | employees |
| `documents.footer_text` | `Made by Talha` | documents |

No `SystemSetting` row is created until an Owner actually changes a value —
until then every key resolves to its registry default (identical to the
previous hardcoded literal), so out-of-the-box behavior is unchanged.

### 3.4 Permissions
- `OrganizationViewSet` write access: superusers only → superusers **or**
  `security.owner_settings` holders. Read unchanged.
- `SettingsSummaryView` (new): GET = any authenticated org member; PATCH =
  `security.owner_settings`.
- No new permission codes added — `security.owner_settings` already existed
  (OWNER only).
- `StepUpGuard(scope="settings")` is **inert** until `"settings"` is added
  to `STEP_UP_PROTECTED_SCOPES` (default is still `"customers,sales"`).

### 3.5 Numbering generators changed
9 call sites total across Sales, Purchases, Khata — each changed one line
at a time to resolve prefix via `get_setting_value()`. Year+sequence logic
and uniqueness enforcement untouched. A prefix change only affects numbers
generated after the change.

### 3.6 Tests performed
`manage.py check` clean; `makemigrations --check --dry-run` clean for
`core`; all `.py` byte-compile; `npx vite build` — 298 modules, no errors.
**Not performed:** actually migrating against Postgres, end-to-end API
exercise, manual UI click-through.

### 3.7 Known issues
- **No `requirements.txt` found — add `Pillow` yourself** (required for
  `ImageField`) before migrating.
- Pre-existing `purchases` migration drift (unrelated to this work) will
  surface next time you run `makemigrations`.
- `documents.footer_text` and other registry values are readable by **any**
  authenticated user via `GET /api/v1/core/settings-summary/` — by design,
  none are sensitive. Only writing requires `security.owner_settings`.
- "Language & Regional" and "Reports" tabs are intentionally static/
  informational (no i18n, no Reports config, per instruction).

---

## 4. Reports Module

Source: `INSTALL.md` (Reports Module Polish Patch v2).

Drop-in replacement for `apps/reports/` and
`frontend/src/features/reports/`, plus two small `apps/core` changes.
Fixes/additions only — no calculations, filters, or other modules touched.

### 4.1 What changed

**1. Printed/exported header + footer**
- PDF: real letterhead (company name, address, phone/email) drawn on
  *every* page via canvas header/footer callback, plus "Made by Talha",
  page number, and generated-at timestamp.
- Browser Print: new `ReportPrintHeader`/`ReportPrintFooter`
  (`ReportPrintChrome.jsx`) — invisible on screen, only renders in
  `@media print`, so on-screen Print now matches the PDF export.
- Company address/phone/email sourced from `Organization` (see schema note
  below).

**2 & 3. PDF content getting cut off**
- Wide tables (7+ columns) now auto-switch the PDF to landscape A4.
  Tested with a 9-column, 60-row table — 8 pages, letterhead/footer
  repeating, header row repeating via `repeatRows=1`.
- Every cell renders as a wrapped Paragraph, so long text wraps instead of
  overlapping.
- No chart-cutoff bug actually existed to reproduce (Reports has no
  embedded chart images — tables + KPI cards only), but defensive
  auto-scaling image support was added to `exporters.build_pdf()` anyway
  (optional `"image"` key per section) for future use.

**4. Employee statement profile picture**
- `Employee.photo` now attaches to the PDF/Excel employee statement
  (top-right of letterhead). Missing/unreadable photo → silently skipped,
  never breaks the report (tested with a nonexistent file path).
- Statements page shows the employee's photo on screen too, reused as the
  print header photo.

**5 & 6. Employee statement daily vs. monthly detail**
- New `apps.reports.services.get_employee_statement_for_reports()`: ≤31
  days → same day-by-day rows as before (delegates to
  `apps.khata.services.get_employee_statement`, unchanged). >31 days →
  reads `EmployeeLedgerEntry` directly and groups by calendar month.
- `apps.khata.services.get_employee_statement` itself was **not** touched
  (shared with Khata's own Employee Khata page) — monthly grouping lives
  entirely in `apps.reports`.
- Verified against real fixture data (8 ledger entries, June–August,
  including a mixed-direction Adjustment) — monthly closing balances and
  final balance matched a hand-computed running balance exactly. Fix along
  the way: Adjustment entries can go either direction, so they're now
  netted by direction instead of summed as magnitudes.

### 4.2 Organization letterhead fields — schema note
`Organization` had no address/phone/email fields. Added 3 optional fields
(`address`, `phone`, `email`, all `blank=True`) via
`apps/core/migrations/0003_organization_letterhead_fields.py`, registered
in Django admin. Until filled in, the header just shows the company name
with nothing invented underneath.

### 4.3 Install steps
1. Overwrite `apps/reports/` entirely.
2. Copy `apps/core/migrations/0003_organization_letterhead_fields.py` in.
3. Merge `apps/core/models.py` (3 new fields) and `apps/core/admin.py`
   (register those fields) — small, clearly scoped diffs.
4. `python manage.py migrate`
5. `/admin/` → Organizations → your org → fill in Address/Phone/Email.
6. Overwrite `frontend/src/features/reports/` and
   `frontend/src/api/reportsService.js`.
7. No new npm packages, no `App.jsx`/`Sidebar.jsx` changes needed.

### 4.4 Verified before sending
`manage.py check` (0 issues); `makemigrations core/reports --check` (no
drift); full `migrate` on clean DB; generated real PDFs and inspected
programmatically (page count/dimensions/text) — landscape only on wide
tables, letterhead + "Made by Talha" on every page of an 8-page doc,
missing photo doesn't crash; real ledger fixture data confirmed monthly
aggregation math; pyflakes clean; full `vite build` clean (all 9 report
pages).

---

## 5. Dashboard Integration

Source: `INTEGRATION_REPORT.md`.

### 5.1 Audit finding
Every module (`accounts`, `core`, `customers`, `suppliers`, `inventory`,
`sales`, `purchases`, `employees`, `khata`, `reports`) plus the frontend
were **already deeply integrated** — Khata reads Customer/Supplier
balances directly from Sales/Purchases; Sales/Purchases services already
wire Inventory ↔ Khata ↔ Payments together in DB transactions; every module
has a real dashboard/report endpoint.

**The one real gap:** the *main* Dashboard rendered from a static "Phase 2
placeholder" mock file (`dashboardMockData.js`), and Quick Action buttons
had no `onClick`/navigation at all.

### 5.2 What was connected

**Frontend — `features/dashboard/`**
- New `useDashboardData.js` hook — single data-fetching layer, calling (in
  parallel, permission-gated, `Promise.allSettled` fault-tolerant):
  `getSalesDashboard()`, `getPurchaseDashboard()`, `getKhataDashboard()`,
  `getInventoryOverview()`, `listItems({stock_status:"low_stock"})`,
  `listKhataTransactions()`, `getSalesReport()`/`getPurchaseReport()`
  (grouped client-side into trend-chart buckets), and new
  `listAuditLogs()` for Recent Activity.
- `QuickActions.jsx` now navigates to real routes, each gated on the
  matching permission code.
- `KpiCardsGrid`, `ChartsSection`, `InventorySummary`,
  `RecentTransactionsTable`, `RecentActivityPanel`, `AlertsPanel`,
  `DashboardHeader` converted from mock data to hook-fed props. No
  fabricated numbers — a KPI a user lacks permission for is omitted, not
  faked.
- `DashboardPage.jsx` now owns the single fetch, with skeleton loading +
  retry-on-error.
- Deleted `features/dashboard/data/dashboardMockData.js`.
- `PurchaseDashboardPage.jsx` — added "Today's Purchases" tile.

**Backend**
- `PurchaseOrderViewSet.dashboard` gained `today_purchases_total` /
  `today_purchases_count` (parity with Sales dashboard).
- `AuditLogSerializer` gained read-only `actor_name`.
- `AuditLogViewSet.queryset` now `select_related("actor")` (avoids N+1).
- New `coreService.js::listAuditLogs()` — thin wrapper over the existing
  `GET /v1/core/audit-logs/` endpoint (no new backend endpoint created).

### 5.3 What was NOT touched
No new Khata/Payment/Inventory/Transaction tables; no changes to
Sales/Purchases/Inventory/Khata business logic or permission checks; no
auth/roles/Settings changes; module-specific dashboards (already wired)
left alone.

### 5.4 Verification performed
`py_compile` on every edited backend file; full `npm run build` (no
errors); `manage.py check` (0 issues); `manage.py migrate` on real sqlite
DB (all 11 apps' migrations applied cleanly); live functional smoke test
via Django test client (real Organization + Owner user through the real
`seed_default_roles` signal, real JWT login) hitting every endpoint the new
hook calls — all 200s, `today_purchases_total` present/correct,
`actor_name` correctly resolved a real UUID to a display name after a real
Khata Adjustment write. All throwaway verification tooling deleted before
packaging.

### 5.5 A genuine pre-existing finding
`GET /api/v1/sales/orders/dashboard/` returned **403** during testing — not
a bug introduced here. `SalesOrderViewSet` is gated by `RequiresStepUp` for
the `"sales"` scope (`STEP_UP_PROTECTED_SCOPES` defaults to
`"customers,sales"`) — deliberate existing security feature. **Practical
effect:** a freshly-logged-in session (no step-up yet) simply won't see
Sales-derived KPIs/trend chart on the Dashboard until step-up is completed
elsewhere — `Promise.allSettled` fails gracefully rather than breaking the
page. Flagged in case this isn't the desired landing-page UX.

### 5.6 Manual testing recommended
1. Log in as different roles (Owner, Sales staff, a role without
   `reports.view`) — confirm KPI grid matches permissions, no console
   errors.
2. Click every Quick Action — confirm correct destination.
3. Create a test sale/purchase/payment — confirm it appears in Recent
   Transactions and the relevant KPI after refresh.
4. Check Recent Activity renders sensibly across different
   action_type/entity_table combinations.

---

## 6. Pricing, Inventory & Unit Conversion Fixes

### 6.1 Item purchase price now updates from real purchases
Source: `FIX_EXPLANATION.md`.

**The problem:** `Item.purchase_price` was a static default, set once,
never updated by later purchases — its help text literally says "Default
cost price used when receiving stock." Meanwhile `Stock.average_cost` was
already a correctly-updated weighted average across every receipt. Neither
field told you "what did I pay *this time*."

**The fix**
- `apps/purchases/services.py::create_goods_receipt()` — right after stock
  is received at a purchase's rate, now also updates `Item.purchase_price`
  to match that rate:
  ```python
  locked_item = Item.objects.select_for_update().get(pk=purchase_item.item_id)
  if locked_item.purchase_price != purchase_item.rate:
      locked_item.purchase_price = purchase_item.rate
      locked_item.save(update_fields=["purchase_price", "updated_at"])
  ```
  Scoped specifically to real Purchase Order receipts — does not fire on
  opening-balance entries or manual adjustments.
- `apps/inventory/serializers.py::ItemDetailSerializer.validate()` — new
  rule: **selling price must exceed purchase price** whenever both are set
  and nonzero. Receiving stock itself is **never blocked** by this rule
  (a logistics event must always succeed); the very next pricing *edit*
  attempt is what gets rejected until fixed.

**Verified:** created item at purchase_price=40/selling_price=80 → received
a real PO at rate=100 → confirmed `purchase_price` became 100,
`selling_price` stayed 80, receipt succeeded → confirmed saving
`selling_price=90` (≤100) rejected, `selling_price=150` accepted →
confirmed a brand-new item with only purchase price set still saves fine.
No frontend changes needed.

### 6.2 Unit-aware pricing, landed cost & precision
Source: `HANDOVER_REPORT.md`. Builds on two earlier fixes (TON→KG
conversion, measurement families) without changing their behavior — all 25
prior tests still pass + 4 new ones (29 total). **Profit & Loss was not
touched** — no P&L code exists in the codebase (built then fully reverted
earlier, per instruction).

**Root cause of Rs 90 vs Rs 90.40/90.41 display bug:** frontend-only.
Backend already computed `90.4054...` correctly via Decimal division; the
shared `formatCurrency()` function had `maximumFractionDigits: 0`, so every
Rupee amount app-wide got rounded to a whole number at render time.

**Backend precision changes**
- Real transactional money (grand totals, discounts, tax, payments,
  allocated charges) stays 2dp — correct, real currency.
- Derived per-unit cost-basis fields — `PurchaseItem.landed_unit_cost`,
  `Item.purchase_price`, `Stock.average_cost`, `StockMovement.unit_cost` —
  widened from 2dp to **6dp** (division results were silently losing
  precision before being computed).
- `ItemDetailSerializer.get_average_cost` no longer pre-rounds to 2dp.

**Frontend precision changes**
- `formatCurrency()` default: 0dp → **2dp** (fixes every existing caller
  app-wide automatically — confirmed no other file builds its own
  `Intl.NumberFormat`).
- New `formatUnitPrice(amount, unitLabel)` — 4dp, for "Rs X.XX/unit"
  values where 2dp could round a real nonzero value to Rs 0.00.

**Unit conversion functions** (`apps.inventory.services`, same
`UNIT_CONVERSION_FACTORS` table, works for WEIGHT/VOLUME/LENGTH/COUNT
identically):
- `convert_price_to_item_unit(item, price, from_unit)` — existing, price
  entered per another unit → converted to the item's base unit (purchase
  side, before it enters the cost basis).
- `convert_price_from_item_unit(item, price_per_item_unit, to_unit)` —
  **new**, the mathematical inverse: base-unit price → any compatible unit
  (e.g. Rs/kg → Rs/gram or Rs/ton). Both round-trip exactly, verified by
  test; never store the derived value — every call recomputes fresh.

**Quantity conversions unchanged:** `convert_to_item_unit()` for purchase
receipts and sales issue/return — already correct from the prior fix, not
touched.

**Selling price vs. inventory cost — kept structurally separate**
- `SalesItem.rate` remains whatever the person types, in whichever unit
  they picked — no conversion for storage.
- Inventory cost basis is a **new, purely informational live preview** on
  the Sale form (client-side, via the JS mirror of
  `convert_price_from_item_unit`), visually distinct (italic, muted) from
  the Rate field. Never sent to the backend, never stored, no bearing on
  what the sale records.

**Charge allocation** (unchanged, re-verified): proportional to each
line's own base value, last line absorbs the rounding remainder so the sum
always equals `transport_charges + other_charges` exactly (confirmed:
2,972.97 + 2,027.03 = 5,000.00 exactly).

**Rounding policy:** backend uses Decimal throughout (no floats anywhere in
money/quantity paths); rounds only at genuine accounting boundaries
(`allocated_charges` at 2dp, cost-basis fields now at 6dp — generous
precision, not final display rounding). Frontend rounds only at the point
of display, inside `formatCurrency`/`formatUnitPrice`.

**Files changed**
- Models/migrations: `inventory/models.py` (3 fields 2dp→6dp),
  `inventory/migrations/0007_widen_cost_precision.py` (new);
  `purchases/models.py` (`landed_unit_cost` 2dp→6dp),
  `purchases/migrations/0009_alter_purchaseitem_landed_unit_cost.py` (new).
- Services: `inventory/services.py` (+`convert_price_from_item_unit`);
  `purchases/services.py` (`recalculate_purchase_totals` quantization
  0.01→0.000001).
- Serializers: `inventory/serializers.py`
  (`get_average_cost` no longer pre-rounds).
- Frontend: `utils/formatCurrency.js`, `utils/unitFamilies.js`
  (+`convertPriceFromItemUnit`/`convertPriceToItemUnit`),
  `PurchaseDetailPage.jsx` (uses `formatUnitPrice`),
  `PurchaseFormPage.jsx`/`.css` (live landed-cost preview),
  `SalesOrderFormPage.jsx`/`.css` (live cost-basis preview, "Rate (Rs/unit)"
  label).

**Test cases performed:** `manage.py check` clean; `makemigrations --check`
no drift; full clean-DB migrate; all 25 prior tests unmodified and passing;
4 new tests (`test_price_conversion_from_base_unit`,
`test_price_conversion_round_trips_to_the_same_value`,
`test_sale_test_case_500_gram_cost_basis`,
`test_selling_price_test_case_ton_sale`) — all matching the brief's exact
expected numbers; manual worked-example verification (Copper 300kg@Rs2200 +
Rubber 5000kg@Rs90, transport Rs3,000 + other Rs2,000) → landed costs
Rs 2,209.9099/kg and Rs 90.405406/kg, matching expected ~Rs 2,209.91 and
~Rs 90.4054, allocated charges summing to exactly Rs 5,000.00; `npm install
&& vite build` clean.

**Remaining / not done**
- Purchase form's live landed-cost preview uses plain JS arithmetic (not
  Decimal) — fine for a non-authoritative preview, can differ from the
  server's exact result by a tiny fraction in edge cases; the saved figure
  always comes from the backend.
- No configurable display-precision setting added (fixed 2dp/4dp defaults
  only).
- Did not audit every report/PDF/export path beyond confirming none bypass
  the shared `formatCurrency` (none found that do).

---

## 7. Known Issues / Action Items Checklist

Pulled together from every report's "before shipping" / "known issues"
sections — use this as your pre-production punch list.

### Must do before production
- [ ] **Add `Pillow`** to your dependency file — no `requirements.txt` was
      found anywhere in the delivered zips, and `Pillow` is required for
      `ImageField` (User avatar, Organization logo). `makemigrations`/
      `migrate` will fail without it.
- [ ] Reconcile `apps/accounts/roles.py` — merged snapshot is **missing**
      `employee.*`/`attendance.*` permission codes.
- [ ] Diff `apps/customers/serializers.py`, `config/settings.py`,
      `config/urls.py`, `frontend/src/App.jsx`,
      `frontend/src/components/layout/Sidebar.jsx` against your live
      project before overwriting with merged copies.
- [ ] Run `python manage.py makemigrations --check` and `migrate` against
      your **real Postgres** database — everything so far was only
      validated against throwaway SQLite.
- [ ] Confirm `apps/purchases/migrations/0005_purchasereturn_deductions.py`
      dependency correctly points at your actual local `0004` migration
      (the one Django auto-generated on your machine, not in any zip).
- [ ] Confirm `apps/suppliers/migrations/0004_supplier_is_walk_in.py`'s
      dependency (`0003_alter_supplier_supplier_code`) matches your real
      migration name — run `showmigrations suppliers` to check.
- [ ] Confirm `apps/sales/migrations/0004_walk_in_customer.py`'s dependency
      on `customers.0006_rename_customers_org_category_idx_...` matches
      your real `customers` migration history.
- [ ] Confirm `frontend/src/api/suppliersService.js` actually exports
      `createSupplier` (used by the new "+ New Supplier" modal).

### Should do before production
- [ ] Manually test avatar upload and Organization logo upload against
      your real media storage (S3/local disk).
- [ ] Fill in Organization Address/Phone/Email in `/admin/` so report
      letterheads have something to show.
- [ ] Decide whether to add audit logging for account actions (user
      created/disabled, role/permission changed, password changed) — not
      built yet, needs a design decision from you.
- [ ] Manual click-through: log in as Owner / Sales staff / a role without
      `reports.view`; confirm Dashboard KPI grid respects permissions.
- [ ] Click every Dashboard Quick Action button; confirm correct
      destination.
- [ ] Create a test sale/purchase/payment; confirm it shows up correctly
      in Recent Transactions and KPIs.
- [ ] Decide whether the Sales-dashboard step-up gate (403 until step-up
      completed) is the UX you want on the *landing* Dashboard specifically.

### Cosmetic / low priority
- [ ] `PurchaseFormPage.jsx` walk-in helper text still says the record
      "creates a real supplier record you can complete later from the
      Suppliers section" — misleading now that walk-ins are hidden from
      that list. Reword if you want.
