# Settings Module — Implementation Report

Verified: Django `check` clean, `makemigrations --check` clean for `core`, all
backend `.py` files byte-compile, frontend `vite build` succeeds (298 modules,
no errors). No existing module's calculations, models, or migrations were
touched beyond what's listed below.

---

## 1. Files created

**Backend**
- `apps/core/migrations/0004_organization_logo.py` — adds `Organization.logo`
- `apps/core/settings_registry.py` — the settings registry + resolver (single source of truth for every configurable key)

**Frontend**
- `frontend/src/api/settingsService.js` — Organization + settings-summary API calls
- `frontend/src/features/settings/SettingsPage.jsx` — main tabbed Settings page
- `frontend/src/features/settings/SettingsPage.css`
- `frontend/src/hooks/useDocumentFooterText.js` — shared footer-text resolver (cached, used by 3 components)

## 2. Files modified

**Backend**
- `apps/core/models.py` — `Organization.logo` field
- `apps/core/serializers.py` — `OrganizationSerializer` now exposes `address`, `phone`, `email`, `logo`, `logo_url`
- `apps/core/permissions.py` — new `IsOwnerSettingsOrReadOnly` permission class
- `apps/core/views.py` — `OrganizationViewSet` permission change + step-up scope; new `SettingsSummaryView`
- `apps/core/urls.py` — mounted `settings-summary/`
- `apps/sales/models.py` — 3 numbering functions read prefix from Settings
- `apps/purchases/models.py` — 3 numbering call sites read prefix from Settings
- `apps/khata/services.py` — 4 numbering call sites (payment, adjustment ×2, loan) read prefix from Settings
- `apps/reports/exporters.py` — `build_pdf`/`build_xlsx`/`build_csv` accept optional `footer_text`
- `apps/reports/views.py` — resolves `documents.footer_text` and passes it to exporters

**Frontend**
- `frontend/src/api/axiosClient.js` — added `settings` step-up scope mapping
- `frontend/src/components/layout/Sidebar.jsx` — Settings nav item now gated on `security.owner_settings`
- `frontend/src/App.jsx` — `/settings` route (`ProtectedRoute → DashboardLayout → RequirePermission → StepUpGuard → SettingsPage`), new `SettingsStepUpGuard`
- `frontend/src/features/employees/components/ReceiptDialog.jsx` — footer text via shared hook
- `frontend/src/features/khata/PaymentReceiptPage.jsx` — footer text via shared hook
- `frontend/src/features/reports/components/ReportPrintChrome.jsx` — footer text via shared hook
- `frontend/src/features/inventory/ItemFormPage.jsx` — pre-fills reorder level from Settings on **new** items only
- `frontend/src/features/employees/EmployeeFormPage.jsx` — pre-fills payment frequency from Settings on **new** employees only

## 3. Database migrations

One migration: `apps/core/migrations/0004_organization_logo.py` — adds
`Organization.logo` (`ImageField`, `blank=True`, `null=True`). Purely
additive; no data touched, no existing field altered.

**⚠️ Action needed on your end:** the project has no `requirements.txt` in
the delivered zip, so I couldn't add it — **you need to add `Pillow`**
(required by Django's `ImageField`) to whatever dependency file/environment
you actually use, or `makemigrations`/`migrate` will fail with an
`ImageField requires Pillow` error.

## 4. Settings added

**Company Profile** (`Organization` model — structured fields):
`name`, `business_type`, `default_currency`, `timezone`, `address`, `phone`,
`email`, `logo`, `is_active` (all pre-existing except `logo`, which is new).

**SystemSetting-backed** (via the registry — see below for full key list).

## 5. SystemSetting keys created (registry)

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

No `SystemSetting` rows are created until an Owner actually changes a value
from the Settings page — until then every key resolves to its registry
default, which is identical to the previous hardcoded literal, so behavior
is unchanged out of the box.

## 6. Permissions changed

- `OrganizationViewSet`: write access (PATCH/PUT) narrowed from
  "superusers only" to "superusers **or** `security.owner_settings` holders."
  Read access unchanged (any authenticated org member). Create/delete
  unchanged (superusers only).
- `SettingsSummaryView` (new): **GET** is any authenticated org member
  (needed so non-Owner create-forms, like adding an inventory item, can
  resolve non-sensitive defaults). **PATCH** requires
  `security.owner_settings`.
- No new permission codes were added — `security.owner_settings` already
  existed in `apps/accounts/roles.py`, granted to `OWNER` only, unchanged.
- Sidebar's Settings nav item and the `/settings` route are both gated on
  `security.owner_settings`.
- `StepUpGuard(scope="settings")` wraps the frontend Settings route, and
  `OrganizationViewSet` carries `step_up_scope = "settings"` — both are
  **inert until `"settings"` is added to `STEP_UP_PROTECTED_SCOPES`** in
  your env (default is still `"customers,sales"`), so this doesn't newly
  restrict anyone until you deliberately turn it on.

## 7. Numbering generators changed

Sales (`_next_sale_number`, `_next_delivery_number`, `_next_return_number`),
Purchases (`purchase_number`, `receipt_number`, `return_number` in
`PurchaseOrder`/`GoodsReceipt`/`PurchaseReturn.save()`), and Khata (payment,
adjustment, adjustment-reversal, loan numbering in `services.py`) — **9 call
sites total**, each changed one line at a time to resolve the prefix from
`get_setting_value()` instead of a literal, with the year+sequence logic
and uniqueness enforcement completely untouched. A prefix change only
affects numbers generated *after* the change; existing numbers are never
re-queried or rewritten.

## 8. Tests performed

- `python manage.py check` → clean, no issues.
- `python manage.py makemigrations --check --dry-run` → no pending changes
  for `core` (confirms the migration matches the model exactly).
- Every `.py` file under `apps/` byte-compiles without error.
- `npx vite build` → 298 modules transformed, build succeeds, no import or
  syntax errors.
- **Not performed** (no database available in this environment): actually
  running the migration against Postgres, exercising the API endpoints
  end-to-end, or a manual click-through of the Settings UI. You should run
  `python manage.py migrate` and the manual checklist from your Section 17
  (create a sales order before and after changing the prefix, upload a
  logo, confirm a non-Owner gets a 403, etc.) before treating this as
  production-verified.

## 9. Known issues / things to double-check

- **No `requirements.txt` found** — add `Pillow` yourself before migrating.
- The pre-existing `purchases` migration drift found by
  `makemigrations --check` (`deduction_amount`/`total_return_amount`/
  `transport_charges` on `PurchaseReturn`) is unrelated to this work — it
  existed before I touched anything — but you'll hit it the next time you
  run `makemigrations` regardless.
- `documents.footer_text` and the other registry values are readable by
  **any authenticated user** (not just Owners) via `GET
  /api/v1/core/settings-summary/`, by design — none of these values are
  sensitive, and other modules' forms need to read defaults for non-Owner
  users. Only writing requires `security.owner_settings`.
- The "Language & Regional" and "Reports" tabs are intentionally
  informational/static — no backend keys exist for them, per your
  instruction not to start i18n or touch Reports' own configuration.
