# Sales + Purchases Integration — Merge Report

This package merges the independently-built **Sales** and **Purchases**
modules into one coexisting set of files, ready to drop into the main
Shezad Enterprise ERP project. **Nothing has been installed into your main
project automatically** — review this, then copy the files over yourself
(commands at the bottom).

No business logic, model fields, calculations, validation rules, or UI
behavior was changed in either module. The only edits made were the
minimum necessary to let both modules coexist in the same codebase.

---

## 1. Conflicts found

### 1a. Real conflict — `apps/inventory/services.py::return_stock()`
Both modules independently added a function called `return_stock()` to
the **same shared file**, with **opposite behavior**:

- Sales' version **increased** stock quantity (goods coming back from a
  customer).
- Purchases' version **decreased** stock quantity (goods going back to a
  supplier).

Same name, same file, contradictory logic — this could not coexist as-is.
**Fix:** renamed to two distinct functions, logic otherwise untouched:
- `return_stock_from_customer()` — the old Sales behavior (increase).
- `return_stock_to_supplier()` — the old Purchases behavior (decrease).

Updated the one call site in each of `apps/sales/services.py` and
`apps/purchases/services.py`, plus docstrings/comments/`help_text` in
`apps/purchases/models.py`, `apps/purchases/apps.py`, and
`apps/purchases/migrations/0001_initial.py` (that migration has never
been applied to your DB yet, since Purchases is new — editing it before
first-run is safe and isn't "changing migration history").

### 1b. Shared file, additive only — `apps/accounts/roles.py`
Both modules independently added their own permission codes (`sale.*` /
`purchase.*`) to the same `DEFAULT_ROLE_PERMISSIONS` dict, both starting
from the same Customers/Suppliers/Inventory-only base. No contradictions
— just two additive diffs off a common ancestor. **Fix:** merged by
union, per role. Cashier/Salesman correctly get no `purchase.*` codes
(Purchases' own version never granted them any), matching each module's
original design.

**⚠️ Important:** neither snapshot included `employee.*` /
`attendance.*` codes (Employees was integrated separately, outside
either module). This merged `roles.py` will need reconciling against
your project's current copy so the Employees permissions aren't lost —
see §9 below.

### 1c. Shared file, single modifier — `apps/customers/serializers.py`
Only Sales touches this file (adds a `_current_balance()` calculation
that folds in outstanding `SalesOrder` amounts, using a lazy
`django_apps.is_installed("apps.sales")` check so it's safe whether or
not Sales is installed). Purchases doesn't touch this file at all. No
conflict — carried over as-is from Sales.

**⚠️ Same caveat as roles.py:** this is a snapshot, not guaranteed to be
byte-identical to your current production `apps/customers/serializers.py`
— diff before overwriting (see §9).

### 1d. Config files — additive only, no real conflict
`config/settings.py` and `config/urls.py`: each module toggled the same
lines (`INSTALLED_APPS`, `STEP_UP_PROTECTED_SCOPES`, `urlpatterns`) but
in complementary, non-overlapping ways. Merged both into the actual
production baseline (see §9 — I used the **Employees** module's copies
of these files as the base, since that's your last confirmed-integrated
state; Sales' and Purchases' own copies of these files were each branched
*before* Employees was merged in and don't have the Employees entries).

### 1e. Frontend — `App.jsx`, `Sidebar.jsx`
Same situation as 1d: Sales' and Purchases' own `App.jsx`/`Sidebar.jsx`
snapshots pre-date Employees integration. Used Employees' copies as the
real baseline and spliced in Sales' and Purchases' route blocks /
imports / `SalesStepUpGuard` component. Turned out **Sidebar.jsx's
`NAV_ITEMS` already had placeholder "Purchases" and "Sales" entries**
(added ahead of either module being built) — just needed
`requiredPermission: "purchase.view"` / `"sale.view"` added to them.

### 1f. No conflicts (verified, not just assumed)
- **Models:** `SalesOrder/SalesItem/...` vs `PurchaseOrder/PurchaseItem/...`
  — zero class-name overlap, both `apps.py` register distinct `AppConfig`
  labels (`sales` / `purchases`).
- **URLs:** `/api/v1/sales/` vs `/api/v1/purchases/` — distinct prefixes,
  distinct router basenames (`salesorder`, `purchase`, etc.) — verified
  no basename collisions.
- **Permission codes:** `sale.*` vs `purchase.*` — no code appears in
  both modules.
- **Migrations:** Sales and Purchases are separate Django apps with
  independent migration chains. Neither depends on the other. Both
  depend on `core`/`inventory` migrations independently (no shared-head
  conflict); Sales' `0003` depends on `accounts.0005`, Purchases' `0003`
  depends on `accounts.0009` — these are just minimum-version floors on
  the same `accounts` history, not a fork, so both apply cleanly in
  either order as long as your `accounts` app already has both of those
  migrations (it should, if Employees is already integrated).
- **`apps/inventory/services.py` — everything except `return_stock`:**
  `receive_stock`, `issue_stock`, `adjust_stock`, `transfer_stock`,
  `submit_transfer`, `complete_transfer`, `cancel_transfer` are
  byte-identical between the two modules' copies — no merge needed, one
  copy kept.

---

## 2. Files created
- `apps/inventory/services.py` — merged (renamed `return_stock` → two functions)
- `apps/accounts/roles.py` — merged (unioned permission lists)
- `MERGE_REPORT.md` (this file)

## 3. Files carried over as-is (single-source, no conflict)
- `apps/sales/**` (all files except `services.py`, see §4)
- `apps/purchases/**` (all files except `services.py`, `models.py`, `apps.py`, `migrations/0001_initial.py` — see §4, cosmetic-only edits)
- `apps/customers/serializers.py` (from Sales — flagged for reconciliation, §9)
- `frontend/src/api/axiosClient.js`, `salesService.js`, `purchasesService.js`
- `frontend/src/components/common/Modal.jsx` + `.css` (new shared component, introduced by Sales; Purchases' dialogs don't use it)
- `frontend/src/features/sales/**`, `frontend/src/features/purchases/**`

## 4. Files modified (integration edits only)
- `apps/sales/services.py` — updated `return_stock` call site + one docstring line to `return_stock_from_customer`
- `apps/purchases/services.py` — updated `return_stock` call site to `return_stock_to_supplier`
- `apps/purchases/models.py` — 4 comment/`help_text` references updated to new function name (cosmetic, no field/schema change)
- `apps/purchases/apps.py` — 1 docstring reference updated
- `apps/purchases/migrations/0001_initial.py` — 1 `help_text` string updated (migration never applied yet — safe)
- `config/settings.py` — `INSTALLED_APPS`: uncommented/added `apps.purchases` and `apps.sales`; `STEP_UP_PROTECTED_SCOPES` default changed from `"customers"` to `"customers,sales"`
- `config/urls.py` — added `path("api/v1/purchases/", ...)` and `path("api/v1/sales/", ...)`
- `frontend/src/components/layout/Sidebar.jsx` — added `requiredPermission` to the existing Purchases/Sales nav entries; updated one doc-comment
- `frontend/src/App.jsx` — added Sales/Purchases page imports, the `SalesStepUpGuard` component, and both modules' `<Route>` blocks

## 5. Files intentionally left untouched
- Everything under `apps/employees/**` — not touched at all, per your instructions.
- `apps/core`, `apps/suppliers`, `apps/customers/models.py`, `apps/inventory/models.py`, `apps/inventory/urls.py`, and any other file neither zip included — not part of this merge, assumed unchanged in your main project.

## 6. Migration changes
None beyond the cosmetic `help_text` edit in `apps/purchases/migrations/0001_initial.py` (§4). No renumbering, no dependency changes, no migrations deleted or faked. Both apps' migration folders are dropped in as-is.

## 7. URL changes
`/api/v1/purchases/` and `/api/v1/sales/` both now mounted in `config/urls.py`, alongside the existing `/api/v1/employees/`. No route points at the wrong app.

## 8. Permission changes
No permission codes removed or weakened. `sale.*` and `purchase.*` codes now coexist in `apps/accounts/roles.py`'s default role grants (§1b). Each app's own `0002_seed_permissions` migration still registers its own codes independently — unchanged.

## 9. ⚠️ Remaining issues — reconcile before installing
Both `sales_complete_module.zip` and `purchases_module_complete.zip` were branched from a project state **before** Employees was integrated. That means, compared to your actual current main project:

- `apps/accounts/roles.py` (merged) is **missing** `employee.*`/`attendance.*` permission codes.
- `apps/customers/serializers.py` (from Sales) may not reflect any changes made to that file during or after Employees integration.
- `config/settings.py` / `config/urls.py` / `App.jsx` / `Sidebar.jsx` were rebuilt starting from the Employees zip's copies (your last known-good baseline) specifically to avoid this problem — but if you've touched any of these four files since sending me the Employees zip, diff before overwriting.

**Recommended step before copying in:** diff each of `apps/accounts/roles.py`, `apps/customers/serializers.py`, `config/settings.py`, `config/urls.py`, `frontend/src/App.jsx`, and `frontend/src/components/layout/Sidebar.jsx` against your live project's current versions, and manually fold in anything this merge doesn't have (mainly: confirm Employees' entries are still present after copying).

No other issues found — `python3 -m py_compile` passes on every `.py` file in this package, and `App.jsx`'s braces/routes structurally balance.

---

## Update — Purchases fixes batch 1

Applied on top of the original merge, no re-integration needed (all three
are purchases-only files, untouched by the Sales side):

- `frontend/src/features/purchases/PurchaseDetailPage.jsx` — Receive/Payment/Return modals now include a date picker (defaulting to today) and strip blank date fields from the payload before sending, since DRF's `DateField` rejects `""` outright.
- `frontend/src/features/purchases/PurchaseFormPage.jsx` — added a unit dropdown per line item, and a "+ New Supplier" inline-create modal (posts via `createSupplier` from `../../api/suppliersService.js`).
- `frontend/src/features/purchases/PurchaseFormPage.css` — styles for the above.

**⚠️ One thing to confirm on your end:** `PurchaseFormPage.jsx` now imports `createSupplier` from `frontend/src/api/suppliersService.js`. That file isn't part of either the Sales or Purchases zip (it's your existing Suppliers module code), so I can't verify it already exports a `createSupplier` function — double check that before wiring this in, or the "+ New Supplier" button will throw on click.

---

## Update — Sales module v2 + Purchases fixes batch 2

### Sales v2 (full module replacement)
This was a full refresh of `apps/sales/**` and `frontend/src/features/sales/**`, not incremental patches. Before replacing, I diffed every shared file (`apps/accounts/roles.py`, `apps/customers/serializers.py`, `apps/inventory/services.py`, `config/settings.py`, `config/urls.py`, `frontend/src/api/axiosClient.js`, `frontend/src/components/common/Modal.*`) between the v1 and v2 sales snapshots — **all identical, byte-for-byte**. So none of those needed re-merging; only `apps/sales/**` and its frontend actually changed.

New in v2:
- **Walk-in customer support** — `SalesOrder.customer` is now nullable; new `walk_in_customer_name`/`walk_in_customer_phone` fields cover sales with no registered Customer record. New migration `0004_walk_in_customer.py`.
- **Unit conversion on stock movement** — a `SalesItem`'s own unit (e.g. "ton") can now differ from the Item's stock-tracking unit (e.g. "kg"); a new `convert_to_item_unit()` helper converts before touching Stock, so a sale doesn't move the wrong quantity.
- **Sales Dashboard** (`SalesDashboardPage.jsx` + a new `dashboard` action on the DRF viewset) — today/month/all-time totals, payment-status breakdown, top customers, top items.
- **Sales Returns list page** (`SalesReturnsListPage.jsx`) and a **Sales tabs** component (`SalesTabs.jsx`) to switch between Dashboard/Orders/Returns without a full reload.
- New dialog components: `DeliveryDialog.jsx`, `PaymentDialog.jsx`, `ReturnDialog.jsx`.
- **Routing restructure:** `/sales` is now the Dashboard (landing page, matching how `/inventory` lands on its Overview). Orders moved to `/sales/orders`, `/sales/orders/new`, `/sales/orders/:id`, `/sales/orders/:id/edit`, `/sales/orders/:id/invoice`. Returns are now their own page at `/sales/returns`. Updated `App.jsx` accordingly — Sidebar's `/sales` link still works as-is since it just lands on the new Dashboard now.

**Conflict handled again:** v2's `apps/sales/services.py` was a fresh independent copy and reverted to calling the shared inventory function as `return_stock()` (the original conflicting name from the very first merge). Re-applied the same fix as before: renamed the call to `return_stock_from_customer()`, updated the module docstring and the `process_sales_return()` docstring to match. No other change made to this file's logic.

**⚠️ New migration dependency to verify:** `apps/sales/migrations/0004_walk_in_customer.py` depends on `('customers', '0006_rename_customers_org_category_idx_customers_organiz_f8a63b_idx_and_more')`. I don't have visibility into your live `apps/customers` migration history — before running `migrate`, confirm your project's `customers` app actually has a migration numbered `0006` with that exact name (run `python manage.py showmigrations apps.customers` to check). If your customers app is at a different migration number, this dependency will need adjusting.

### Purchases fixes batch 2
- **`apps/purchases/services.py`** — real bug fix: `_recognize_payable` (renamed from `_recognize_payable_if_first_receipt`) was checking "is this the first receipt?" *after* creating the current receipt's row, so the query always found the receipt it was sitting inside of and the check always came back false — the supplier payable was never actually being recognized on any receipt. Fixed by checking `is_first_receipt` before creating the row. Logic and structure otherwise unchanged.
  - Same `return_stock` reversion as Sales — re-applied the `return_stock_to_supplier()` rename to this file, same as before.
- **`PurchaseDetailPage.jsx` / `.css`** — payment amount now pre-fills with the outstanding balance, plus a "Pay Full Balance" quick-fill button and an exact-amount readout next to the (possibly-rounded) balance display. Confirmed this file still includes all of batch 1's date-picker fixes — batch 2 was cumulative, nothing lost.
- **`PurchaseDashboardPage.jsx`** — added "Total Returns Value" and "Net Purchase Value" stat cards.

No conflicts between this batch and Sales v2 — both only touch their own app's files.

---

## Update — Purchases fixes batch 3

Bigger batch this time — new backend fields, a new migration, and a shared `App.jsx` change (Purchases now has its own Dashboard/Returns/Tabs structure, mirroring what Sales v2 got).

### Backend
- **`models.py` / `migrations/0005_purchasereturn_deductions.py`** — `PurchaseReturn` gets two new fields: `deduction_amount` (a supplier's restocking/handling fee) and `transport_charges` (cost of shipping goods back). `total_return_amount` is now the **net** figure — gross return value minus both of those — which is what actually gets credited against the supplier's balance. New computed property `gross_return_value` (`total_return_amount + deduction_amount + transport_charges`) for showing the pre-deduction figure without storing it redundantly.
- **`serializers.py` / `admin.py`** — expose the two new fields and `gross_return_value` (read-only).
- **`services.py`** — `create_purchase_return()` now accepts `deduction_amount`/`transport_charges`, validates both are non-negative and that together they can't exceed the gross return value (rejects with a clear error instead of letting the refund go negative). Re-applied the standing `return_stock_to_supplier()` rename to this fresh copy.
- **`views.py`** — Purchase Dashboard endpoint now also returns a payment-status breakdown, top 5 suppliers by value, and top 5 purchased items — matching the shape Sales' dashboard already returns. The return-creation endpoint now passes through the two new fields.

**⚠️ Migration renumbering — action needed on your end:** the new migration arrived named `0004_purchasereturn_deductions.py`, depending on `0003`. But your project already has its own `0004` — the index-rename migration Django generated for you earlier (`0004_rename_goods_recei_organiz_182f22_idx_..._and_more`). Two different `0004`s both branching off `0003` would be a real migration-graph conflict. **I renamed it to `0005_purchasereturn_deductions.py` and re-pointed its dependency at your actual `0004`** (by the exact filename from your terminal output earlier in this conversation). This is in the zip as `apps/purchases/migrations/0005_purchasereturn_deductions.py` — **do not overwrite your whole `migrations/` folder with mine; only add this one new file to it**, since your local folder already has the `0004` migration that isn't part of this zip at all (it only exists on your machine, generated by your own earlier `makemigrations` run).

### Frontend
- **New:** `PurchaseDashboardPage.css`, `PurchaseReturnsListPage.jsx`/`.css`, `PurchaseTabs.jsx`/`.css` — a returns list page and a tabbed nav (Dashboard/Orders/Returns) for the Purchases module, same pattern as Sales' `SalesTabs`.
- **`App.jsx`** — added the `PurchaseReturnsListPage` import and a new `/purchases/returns` route, positioned alongside the existing `/purchases/dashboard` route. Nothing about Sales' routes or the `SalesStepUpGuard` was touched.
- **`PurchaseDashboardPage.jsx`, `PurchaseDetailPage.jsx`/`.css`, `PurchaseFormPage.jsx`/`.css`, `PurchasesListPage.jsx`** — updated in place to match the backend changes and wire in the new Tabs component. Confirmed all of batch 1's and batch 2's earlier fixes (date pickers, "+ New Supplier" modal, "Pay Full Balance" button, unit dropdown) are still present — this batch was cumulative, nothing lost.

No conflicts with Sales — Purchases' own files only, plus the one shared-file (`App.jsx`) edit described above.

---

## Update — Dashboard fix + Returns table fix

Three small, targeted fixes, each independent, no shared files, no conflicts:

- **`apps/purchases/views.py`** — `outstanding_supplier_payable` on the dashboard was summing every supplier's `current_balance` directly, including negative balances (a supplier can go negative when goods are returned after being paid in full — that's a credit *we're* owed, not something we owe *them*). A supplier owing us money isn't a payable, so it shouldn't offset the total downward. Fixed to floor each supplier's contribution at 0 before summing — "outstanding payable" now means sum of what's actually owed, not net-of-credits.
- **`frontend/src/features/purchases/PurchaseDashboardPage.jsx`** — added back a "Total Return Amount" stat card in the secondary stats row.
- **`frontend/src/features/purchases/PurchaseReturnsListPage.css`** — fixed table layout: explicit per-column widths (`table-layout: fixed`) so the Reason column actually wraps instead of stretching the whole table wider than its container.

---

## Update — Supplier code crash fix (outside Sales/Purchases scope)

`apps/suppliers/models.py` — **this file was never part of either the Sales or Purchases zip**; it's your existing Suppliers module, provided standalone this time. No diff/merge was needed against anything in this package — added as-is for delivery convenience only.

**The bug:** `Supplier.supplier_code` used to be a required, manually-typed field with no corresponding field in the UI to satisfy it — form submission would fail validation with nothing to fill in. Separately, any legacy manually-entered code that didn't match the `SUP-####` pattern (e.g. `SUP-2026-002`) would crash the DB-level numeric cast used to compute the next sequential number — meaning **every subsequent supplier creation** would 500 until that one legacy row was fixed by hand.

**The fix:** `supplier_code` now auto-generates sequentially (`SUP-0001`, `SUP-0002`, ...) the same way `Customer` codes already do, using `select_for_update()` inside a transaction to avoid race conditions. The number-finding step now filters in Python instead of at the DB level, so a malformed legacy code is just skipped when computing the next number, not a standing landmine for every future insert.

---

## Update — Sales module v3 (refunds, deductions, return-proof photos)

Same process as v2: diffed every shared file (`roles.py`, `customers/serializers.py`, `settings.py`, `urls.py`, `App.jsx`, `axiosClient.js`, `Modal.*`) against what's already merged — **all identical**, nothing to re-merge. Only `apps/inventory/services.py` (the one recurring conflict) and `apps/sales/**` actually changed.

### What's new
- **Refunds on returns** — `process_sales_return()` now optionally takes a `refund_amount`/`refund_method`. When provided, it's recorded as a `SalesPayment` with a new `is_refund=True` flag and `related_return` link. `recalculate_payment_state()` now subtracts refund payments instead of adding them, so `amount_paid`/`amount_due` move the correct direction when money goes back to a customer. A return with no refund (exchange / store credit) works exactly as before — the field is optional.
- **Deductions on returns** — new `deduction_amount`/`deduction_notes` on `SalesReturn`, for compensation (e.g. transport charges) kept rather than refunded. Independent of whether any cash refund happens at all.
- **Return-proof photos** — `SalesDocument` gets a new optional `sales_return` link and a `return_proof` document type, so a bill/receipt photo can be attached specifically to a return (fraud deterrent, not required). Cross-org scoping on this new field is checked server-side the same way the existing `sale` field already was.
- **New migration `0005_refunds_and_return_documents.py`**, depends on `0004_walk_in_customer` — **no renumbering needed this time**, unlike Purchases: your project hasn't generated any local-only migrations for the `sales` app the way it did for `purchases`, so this drops in cleanly at `0005`.
- **Frontend:** new `ProcessReturnDialog.jsx` component (warehouse selection + optional refund amount/method + deduction amount/notes + optional bill-photo upload) replaces the old plain confirm-dialog for the "Process Return" action in `SalesOrderDetailPage.jsx`. The returns/payments tables there now show refund amounts and a "Refund" badge. `salesService.js`'s `processSalesReturn()` signature changed from `(id, warehouse)` to `(id, payload)` to carry the new optional fields — and `uploadSalesDocument()` gained an optional `salesReturnId` parameter.
- Also includes what looks like a small personal touch on `SalesInvoicePage.jsx` — a return-policy note and a footer credit line. Not a functional change, left as-is since it's your own file content.

Standing fix re-applied as usual: `apps/inventory/services.py`'s `return_stock()` reverted to the shared/conflicting name again in this snapshot (expected — every independent Sales snapshot ships its own copy) — renamed back to `return_stock_from_customer()`, same as every previous update.

No conflicts with Purchases — this batch only touches Sales' own files plus the shared `inventory/services.py` conflict that's handled the same way every time.

---

## Update — Sales module v4 (fully-returned sales no longer show as unpaid)

Same process as v2/v3: every shared file (`roles.py`, `customers/serializers.py`, `settings.py`, `urls.py`, `App.jsx`, `axiosClient.js`, `Modal.*`) diffed **identical** to what's already merged — nothing to redo there. Only `apps/inventory/services.py` (the standing `return_stock` conflict, renamed the same way as every prior update) and `apps/sales/**` changed.

### The bug this fixes
Before this update, a sale that was **fully returned** (100% of it sent back) still showed as `Unpaid`/`Partially Paid`/`Overdue` and kept counting toward "Outstanding Balance" on the dashboard — because `amount_due` was calculated against the sale's original `grand_total`, which doesn't shrink when goods come back. A fully-returned sale has no remaining goods obligation, so it shouldn't look like money is still owed on it.

### The fix
- New `SalesOrder.RETURNED` payment-status value (`"returned"`), migration `0006_returned_payment_status.py` (depends on `0005`, drops in clean — no renumbering needed, same as `0005`).
- `recalculate_payment_state()` now measures `amount_due` against an **active total** (`grand_total` minus the dollar value of everything returned so far, prorated per line off that line's own `line_total` so discounts/tax are accounted for correctly) instead of the raw `grand_total`. Once nothing active remains, the sale flips to `RETURNED` status instead of `Unpaid`. A partially-returned sale keeps its normal status, just measured against the smaller active total.
- `amount_paid` itself is untouched — still the true net cash figure (collected minus refunds) from v3.
- `process_sales_return()` now always calls `recalculate_payment_state()` after processing, not only when a refund payment was created — since returned-quantity changing alone can shrink the active total, even with zero cash refund involved.
- Dashboard's payment-status breakdown and the Sales list/detail pages' status badges updated to include the new `"returned"` bucket. On order list/detail pages, the separate red "Returned" badge (from `has_returns`) is now suppressed when the payment-status badge already reads "Returned", avoiding a redundant double-badge on the same order.

No conflicts with Purchases.

---

## Update — Walk-in supplier fix

Your fix, integrated as-is — I'd started building an equivalent from scratch (nullable FK + separate name/phone fields, mirroring Sales' walk-in customer pattern) when you sent this, so stopped and used yours instead since it's a cleaner, more surgical approach.

**The bug:** the "+ New Supplier" flow in `PurchaseFormPage.jsx` was labeled "Walk-in Supplier" but actually called `createSupplier()` with no distinguishing flag — every walk-in got saved as a normal, permanent `Supplier` row, cluttering the main Suppliers list with one-off names.

**The fix — a new `Supplier.is_walk_in` flag, not a separate no-record path:**
- `apps/suppliers/models.py` — new `is_walk_in` BooleanField, default `False`.
- `apps/suppliers/migrations/0004_supplier_is_walk_in.py` — adds the column.
- `apps/suppliers/serializers.py` — `is_walk_in` is writable on `SupplierCreateUpdateSerializer` (defaults to `False`; the normal Supplier create/edit form never sends it) but **read-only** on `SupplierDetailSerializer`, so a walk-in flag can't be flipped later via edit.
- `apps/suppliers/views.py` — `SupplierViewSet.get_queryset()` now filters `is_walk_in=False` on the list action, so walk-ins are excluded from the main directory. Fetching one directly by ID (e.g. from a Purchase's detail page) still works normally.
- `frontend/src/features/purchases/PurchaseFormPage.jsx` — one-line change: the walk-in create payload now sends `is_walk_in: true`.

A walk-in supplier is still a real `Supplier` row under the hood (Purchases' payable/balance tracking, GoodsReceipt, and PurchaseReturn all depend on a real FK to Supplier) — it's just hidden from the list view, not actually absent from the database. Functionally this solves the complaint (no more clutter in the visible Suppliers section) even though it's architecturally different from how Sales' walk-in customer works (which truly never creates a Customer row).

**⚠️ Two things to verify on your end:**
1. This is the first time I've had `apps/suppliers/serializers.py` and `views.py` at all — neither was ever part of the Sales or Purchases zips, so I have no baseline to diff against and can't confirm these don't conflict with any other changes you may have made to those two files independently. Worth a quick review before overwriting.
2. `0004_supplier_is_walk_in.py` depends on `suppliers.0003_alter_supplier_supplier_code` — my best guess at the migration name Django would have auto-generated after the earlier `supplier_code` crash fix, but never confirmed. Run `python manage.py showmigrations suppliers` before migrating; if the real name differs, the dependency needs updating (same renumbering situation as Purchases' migration earlier in this project).

**Also noted, not part of the fix, no action needed:** `PurchaseFormPage.jsx`'s helper text still reads *"This creates a real supplier record you can complete later from the Suppliers section"* — now slightly misleading since it won't appear there. Cosmetic only, left as you sent it; say the word if you want it reworded.

## 10. Commands to install into your main project

Run these from your main project root, pointing at wherever you unzip this package (`<merged>`):

```bash
# Backend — Sales app: safe to copy wholesale (no local-only files on your side)
cp -r <merged>/apps/sales apps/sales

# Backend — Purchases app: DO NOT copy the whole folder wholesale anymore.
# Your local apps/purchases/migrations/ has a migration that only exists on
# your machine (0004_rename_goods_recei_organiz_182f22_idx_..._and_more,
# generated by your own earlier `makemigrations purchases` run) — it is
# NOT in this zip. Copy everything else, then add just the one new
# migration file:
cp <merged>/apps/purchases/models.py apps/purchases/models.py
cp <merged>/apps/purchases/serializers.py apps/purchases/serializers.py
cp <merged>/apps/purchases/services.py apps/purchases/services.py
cp <merged>/apps/purchases/views.py apps/purchases/views.py
cp <merged>/apps/purchases/admin.py apps/purchases/admin.py
cp <merged>/apps/purchases/migrations/0005_purchasereturn_deductions.py apps/purchases/migrations/0005_purchasereturn_deductions.py

# Backend — shared files: DIFF THESE FIRST (see §9), then copy
cp <merged>/apps/inventory/services.py apps/inventory/services.py
cp <merged>/apps/accounts/roles.py apps/accounts/roles.py       # reconcile employee.* codes first!
cp <merged>/apps/customers/serializers.py apps/customers/serializers.py
cp <merged>/config/settings.py config/settings.py                # reconcile against your live copy first!
cp <merged>/config/urls.py config/urls.py

# Frontend
cp <merged>/frontend/src/App.jsx frontend/src/App.jsx            # reconcile against your live copy first!
cp <merged>/frontend/src/components/layout/Sidebar.jsx frontend/src/components/layout/Sidebar.jsx
cp <merged>/frontend/src/components/common/Modal.jsx frontend/src/components/common/Modal.jsx
cp <merged>/frontend/src/components/common/Modal.css frontend/src/components/common/Modal.css
cp <merged>/frontend/src/api/axiosClient.js frontend/src/api/axiosClient.js   # reconcile if you've since modified it
cp <merged>/frontend/src/api/salesService.js frontend/src/api/salesService.js
cp <merged>/frontend/src/api/purchasesService.js frontend/src/api/purchasesService.js
cp -r <merged>/frontend/src/features/sales frontend/src/features/sales
cp -r <merged>/frontend/src/features/purchases frontend/src/features/purchases

# Then verify
python manage.py check
python manage.py makemigrations --check
python manage.py showmigrations apps.sales apps.purchases
python manage.py migrate   # only once you're satisfied with the diffs above
```

No destructive commands were run or are suggested here — no `flush`, no `migrate --fake`, no `git reset --hard`, no DB drops.
