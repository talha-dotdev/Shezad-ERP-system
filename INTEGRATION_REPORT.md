# Shezad Enterprise ERP — Dashboard Integration Report

## 1. Audit finding (Phase 0)

Before changing anything, I audited every module (`apps/accounts`, `core`,
`customers`, `suppliers`, `inventory`, `sales`, `purchases`, `employees`,
`khata`, `reports`) plus the full React frontend (`frontend/src`).

**Conclusion: the backend and the rest of the frontend were already
deeply integrated**, not a set of disconnected modules:

- `apps/khata/services.py` reads Customer/Supplier balances directly from
  `apps.sales` / `apps.purchases` rather than duplicating them — the
  module's own docstring documents this design explicitly.
- `apps/sales/services.py::confirm_sale`, `process_sales_return`,
  `apps/purchases/services.py::create_goods_receipt`,
  `record_purchase_payment`, etc. already wire
  Sales/Purchases ↔ Inventory ↔ Khata ↔ Payments together, wrapped in DB
  transactions, with duplicate-transaction guards.
- Every module has a real dashboard/report endpoint
  (`SalesOrderViewSet.dashboard`, `PurchaseOrderViewSet.dashboard`,
  `KhataDashboardView`, `ItemViewSet.overview`,
  `apps.reports.services`), and `App.jsx` already routes every module's
  pages (Sales, Purchases, Inventory, Employees, Khata, Reports,
  Settings) to real, permission-gated components.

**The one real gap** — and the thing you pointed at — was the **main
Dashboard**: `DashboardPage.jsx` rendered entirely from a static
"Phase 2 placeholder" mock file (`dashboardMockData.js`), and its Quick
Action buttons had no `onClick`/navigation at all (a stale code comment
claimed the target pages didn't exist yet — they do).

## 2. What was connected

### Frontend — `features/dashboard/`
- **New `useDashboardData.js` hook** — the single data-fetching layer for
  the Dashboard. Calls, in parallel and independently permission-gated
  (`hasPermission`) and fault-tolerant (`Promise.allSettled`):
  - `getSalesDashboard()` — today/month sales, outstanding balance
  - `getPurchaseDashboard()` — today/month purchases, outstanding payable
  - `getKhataDashboard()` — receivables/payables/cash summary
  - `getInventoryOverview()` — stock value, low-stock/out-of-stock counts
  - `listItems({stock_status: "low_stock"})` — feeds the Alerts panel
  - `listKhataTransactions()` — feeds Recent Transactions (same merged
    feed the `/khata/transactions` page uses)
  - `getSalesReport()` / `getPurchaseReport()` — their `register` rows
    are grouped client-side into 7-day/4-week buckets for the trend
    charts (no new report endpoint needed)
  - `listAuditLogs()` (new, see below) — feeds Recent Activity
- **`QuickActions.jsx`** — now navigates to the real routes
  (`/sales/orders/new`, `/purchases/new`, `/customers/new`,
  `/suppliers/new`, `/khata/payments`, `/inventory/stock`), each gated
  on the same permission code its target route already requires.
- **`KpiCardsGrid`, `ChartsSection`, `InventorySummary`,
  `RecentTransactionsTable`, `RecentActivityPanel`, `AlertsPanel`,
  `DashboardHeader`** — converted from mock-data imports to props fed by
  the hook. Empty/loading/error states preserved (no fabricated numbers
  — a KPI a user lacks permission for is simply omitted, not faked).
- **`DashboardPage.jsx`** — now owns the single data fetch via the hook,
  with a skeleton loading state and a retry-on-error banner.
- Deleted `features/dashboard/data/dashboardMockData.js` (no longer used
  anywhere).
- **`PurchaseDashboardPage.jsx`** — added a "Today's Purchases" tile for
  parity with the Sales Dashboard, now that the field exists (see below).

### Backend — small, additive, no duplicate systems
- **`apps/purchases/views.py`** — `PurchaseOrderViewSet.dashboard` gained
  `today_purchases_total` / `today_purchases_count`, computed the exact
  same way `SalesOrderViewSet.dashboard` already computes
  `today_sales_total`. This was a genuine parity gap (Sales dashboard had
  a "today" figure, Purchases didn't) needed for the KPI grid.
- **`apps/core/serializers.py`** — `AuditLogSerializer` gained a
  read-only `actor_name` field (resolves the `actor` FK to a display
  name) so the Dashboard's Recent Activity panel can render "Ali
  confirmed Sale #..." instead of a raw user id. Every existing field is
  unchanged.
- **`apps/core/views.py`** — `AuditLogViewSet.queryset` now
  `select_related("actor")` (avoids an N+1 query from the new field).
- **New frontend call**: `coreService.js::listAuditLogs()` — thin
  wrapper over the existing (already permissioned, already
  organization-scoped) `GET /v1/core/audit-logs/` endpoint. No new
  backend endpoint was created; this endpoint already existed and was
  simply never called from the frontend.

## 3. What was *not* touched, and why

Per your "do not rebuild / do not duplicate" rules, nothing else was
changed:
- No new Khata, Payment, Inventory, or Transaction tables.
- No changes to Sales/Purchases/Inventory/Khata business logic,
  confirm/return/payment workflows, or permission checks.
- No changes to authentication, roles, or Settings.
- The Sales/Purchase/Khata module-specific dashboards
  (`SalesDashboardPage`, `PurchaseDashboardPage`, `KhataDashboardPage`)
  were already wired to real data — only the *main* Dashboard needed
  fixing, plus the one small parity field.

## 4. Verification performed

I did more than a syntax check — I actually stood up the project locally
(venv, pinned dependency versions matching `settings.py`, a throwaway
sqlite override so I didn't need your Postgres/`.env`) and ran it for
real:

- `python3 -m py_compile` on every edited backend file — clean.
- **Full frontend build** (`npm install && npm run build`) — succeeds
  with no errors, confirming every new import/prop wiring resolves
  correctly across the whole app.
- **`manage.py check`** — system check framework, 0 issues.
- **`manage.py migrate`** against a real (sqlite) database — every one
  of your existing migrations across all 11 apps applied cleanly,
  confirming the schema is sound end-to-end.
- **Live functional smoke test** using Django's test client: created a
  real Organization + Owner user (through the real
  `seed_default_roles` signal, so real permissions), logged in through
  the real JWT login endpoint, and hit the actual endpoints the new
  Dashboard hook calls:
  - `GET /api/v1/purchases/purchases/dashboard/` → 200, confirmed the
    new `today_purchases_total` field is present and correct.
  - `GET /api/v1/khata/dashboard/`, `GET /api/v1/inventory/items/overview/`
    → 200.
  - `GET /api/v1/core/audit-logs/` → 200. Then I made a **real write**
    (a Khata Adjustment, which writes an `AuditLog` row directly in
    `apps.khata.services`) and re-fetched: the new `actor_name` field
    correctly resolved the raw `actor` UUID to `"Verify Owner"` — exactly
    what the Recent Activity panel needs.
  - Confirmed the Sales/Purchase Report `register` rows really do use
    `date`/`total` field names, matching what the trend-chart grouping
    in `useDashboardData.js` expects.
  - Confirmed the Inventory `stock_status=low_stock` filter param
    (used for the Alerts panel) is the real, correct param name.

I deleted all of this throwaway verification tooling
(`settings_check.py`, the smoke-test script, `.env`, the sqlite file)
before packaging the deliverable — none of it ships.

### A genuine (pre-existing) finding from this testing

`GET /api/v1/sales/orders/dashboard/` returned **403** in my test run —
not a bug I introduced. `SalesOrderViewSet` (the whole viewset,
including its `dashboard` action) is gated by `RequiresStepUp` for the
`"sales"` scope (`STEP_UP_PROTECTED_SCOPES` defaults to
`"customers,sales"` in `settings.py`) — a deliberate existing security
feature requiring a fresh re-authentication step before a session can
touch Sales or Customers data at all, not something specific to the
dashboard.

**Practical effect on the main Dashboard:** for a session that hasn't
completed step-up re-auth yet, the Sales-derived KPIs (Today's Sales,
This Month's Sales, Outstanding Sales Balance) and the Sales-report
trend chart will simply be absent from the Dashboard — the hook's
`Promise.allSettled` means this fails gracefully rather than breaking
the page, which is arguably the correct behavior given the existing
security design. But it's worth knowing this is why a freshly-logged-in
user might see fewer KPI tiles until they complete a step-up check
somewhere else in the app first. This is pre-existing behavior, not
something this integration pass changed — flagging it here in case it's
not the UX you want for the *landing* page specifically.


## 5. Manual testing recommended before you ship this

1. Log in as a few different roles (Owner, Sales staff, a role without
   `reports.view`) and confirm the Dashboard KPI grid only shows what
   that role has permission to see, with no console errors.
2. Click every Quick Action button and confirm it lands on the correct
   form.
3. Create a test sale/purchase/payment and confirm it shows up in
   Recent Transactions and the relevant KPI on a page refresh.
4. Check Recent Activity renders sensible text for a few different
   `action_type`/`entity_table` combinations (Create/Update/Cancel/Adjust
   across Sales/Purchases/Khata/Employees).

## 6. Files changed

See the accompanying zip — same relative paths as your uploaded project,
so they can be copied directly back over `apps/` and `frontend/src/`:

- `apps/purchases/views.py`
- `apps/core/serializers.py`
- `apps/core/views.py`
- `frontend/src/api/coreService.js`
- `frontend/src/features/dashboard/DashboardPage.jsx`
- `frontend/src/features/dashboard/DashboardPage.css`
- `frontend/src/features/dashboard/useDashboardData.js` (new)
- `frontend/src/features/dashboard/components/*.jsx` / `*.css` (KpiCardsGrid,
  QuickActions, ChartsSection, InventorySummary, RecentTransactionsTable,
  RecentActivityPanel, AlertsPanel, DashboardHeader, KpiCard)
- `frontend/src/features/purchases/PurchaseDashboardPage.jsx`
- `frontend/src/features/dashboard/data/dashboardMockData.js` — **deleted**
