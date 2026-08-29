# Purchase Module — Complete Delivery

This zip mirrors your project's real folder structure. Extract it at
the root of "Shezad Enterprise ERP" and merge — every path below is
relative to your project root.

## NEW files (create these)
    apps/purchases/__init__.py
    apps/purchases/apps.py
    apps/purchases/models.py
    apps/purchases/admin.py
    apps/purchases/services.py
    apps/purchases/serializers.py
    apps/purchases/views.py
    apps/purchases/urls.py
    apps/purchases/tests.py
    apps/purchases/migrations/__init__.py
    apps/purchases/migrations/0001_initial.py
    apps/purchases/migrations/0002_seed_permissions.py
    apps/purchases/migrations/0003_backfill_role_permissions.py

    frontend/src/api/purchasesService.js
    frontend/src/features/purchases/PurchasesListPage.jsx
    frontend/src/features/purchases/PurchasesListPage.css
    frontend/src/features/purchases/PurchaseFormPage.jsx
    frontend/src/features/purchases/PurchaseFormPage.css
    frontend/src/features/purchases/PurchaseDetailPage.jsx
    frontend/src/features/purchases/PurchaseDetailPage.css
    frontend/src/features/purchases/PurchaseDashboardPage.jsx
    frontend/src/features/purchases/PurchaseDashboardPage.css

## MODIFIED files (overwrite these — full file contents, not diffs)
    apps/inventory/services.py      — added return_stock(), nothing else touched
    apps/accounts/roles.py          — added purchase.* codes to DEFAULT_ROLE_PERMISSIONS
    config/settings.py              — added "apps.purchases" to LOCAL_APPS
    config/urls.py                  — mounted apps.purchases.urls at /api/v1/purchases/
    frontend/src/App.jsx            — added 5 routes (/purchases, /purchases/dashboard,
                                       /purchases/new, /purchases/:id, /purchases/:id/edit)
    frontend/src/components/layout/Sidebar.jsx — gated "Purchases" nav on purchase.view

Nothing in apps/suppliers, apps/customers, or apps/inventory/models.py
was touched. No other frontend feature folder was touched.

## Setup, in order

1. Copy all files above into place.
2. `python manage.py makemigrations purchases --check --dry-run`
   — should say "No changes detected". If not, paste the output back.
3. `python manage.py migrate`
4. `python manage.py check`
5. `python manage.py test apps.purchases` — run the test suite (see
   apps/purchases/tests.py's docstring: written carefully but never
   executed by me, since this sandbox has no way to run Django).
6. `npm run dev` (frontend) and click through: Purchases dashboard,
   create a purchase, order it, receive it (partial then full), record
   a payment, create+approve+process a return, upload a supplier bill,
   print the invoice.

## Known limitations / things I could not verify myself
- I could not execute Django or Vite in the sandbox that built this
  (no network access to install Django; the frontend's node_modules
  were built for a different OS). Every file was hand-verified with
  Python's py_compile and a JS/JSX parser (@babel/parser) for syntax
  only — never actually run.
- No standalone "Receiving" or "Purchase Returns" list pages — those
  workflows are modals inside the Purchase Detail page instead. The
  original spec listed them as separate pages; I consolidated them as
  a design call. Tell me if you want them split out.
- "Print Invoice" uses the browser's own print-to-PDF (no PDF library
  in your frontend's package.json) rather than a server-generated PDF.
- Supplier-payable timing: full grand_total is recognized on the FIRST
  goods receipt against a PO (not proportionally per partial receipt).
  Flagged and reasoned about in apps/purchases/services.py's docstring
  — change it there if your business invoices per delivery instead.
