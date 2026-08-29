# Shezad Enterprise ERP — Unit-Aware Pricing, Landed Cost & Precision

Builds on the previous two fixes without changing their behavior. All 25 of
their tests still pass unmodified, plus 4 new ones for this fix (29 total).
Profit & Loss was not touched — no P&L code exists in this codebase right
now (it was implemented then fully reverted in an earlier task, per your
instruction), so there was nothing to conflict with or leave alone.

## 1. What caused the landed cost to display as Rs 90 instead of Rs 90.40/Rs 90.41?

**A frontend bug, not a backend one.** The backend was already computing
the correct number — `recalculate_purchase_totals` genuinely produces
`90.4054...` via Decimal division. The single shared money-formatting
function used by *every* currency display in the frontend,
`formatCurrency()`, had `maximumFractionDigits: 0` — it rounded every
Rupee amount anywhere in the app down to a whole number before rendering
it, regardless of what the backend actually sent. `Rs 90.4054` became
`Rs 90` the moment it hit the screen, not before.

## 2. What precision is now retained in the backend?

- **Real transactional money** (grand totals, discounts, tax, payments,
  allocated charges) stays at 2 decimal places — that's correct, it's real
  currency changing hands, and Pakistani Rupees don't meaningfully
  subdivide further in practice.
- **Derived per-unit cost-basis fields** — `PurchaseItem.landed_unit_cost`,
  `Item.purchase_price`, `Stock.average_cost`, `StockMovement.unit_cost` —
  were widened from 2 to **6 decimal places**. These are division results
  (`total landed value ÷ quantity`), and 2dp was silently discarding
  exactly the precision a GRAM/ML/CM-equivalent price needs before it was
  ever computed. `Stock.average_cost` in particular is the canonical value
  every later unit-equivalent price is derived from, so this was the most
  important one to fix.
- `ItemDetailSerializer.get_average_cost` no longer pre-rounds to 2dp
  before returning it via the API — it now returns the full-precision
  weighted average, letting the frontend/any consumer decide display
  precision.
- The deterministic remainder-allocation for `allocated_charges` (so per-
  line allocated transport/other charges sum to *exactly* the header
  total, not an approximation) was already correctly implemented before
  this fix — verified, not changed.

## 3. What precision is shown in the frontend?

- `formatCurrency()` — default changed from 0 to **2 decimal places**
  (e.g. totals, invoice amounts, KPI cards). Every existing caller across
  the app benefits from this fix automatically, since it's the one shared
  function everything already routed through (confirmed no other file
  builds its own `Intl.NumberFormat({style: "currency", ...})`).
- New `formatUnitPrice(amount, unitLabel)` — the standard way to show any
  "Rs X.XX/unit" value, at **4 decimal places**, specifically because a
  per-base-unit price (Rs/gram, Rs/ml) is exactly where 2dp can round a
  real, nonzero value away to Rs 0.00.

## 4. How are KG/TON/GRAM prices converted?

Two functions in `apps.inventory.services`, both driven by the same
`Item.UNIT_CONVERSION_FACTORS` table the previous measurement-family fix
built (no hardcoding specific to weight — the same functions handle
VOLUME/LENGTH/COUNT identically):

- `convert_price_to_item_unit(item, price, from_unit)` — a price entered
  per some other unit (e.g. Rs 100,000/ton), converted into price-per-the-
  item's-own-base-unit (Rs 100/kg). Used on the **purchase** side, before
  a rate becomes part of the cost basis.
- `convert_price_from_item_unit(item, price_per_item_unit, to_unit)` — new
  in this fix, the exact mathematical inverse: a price already in the
  item's base unit (e.g. `Stock.average_cost`, Rs 120/kg), converted to an
  equivalent price in any other compatible unit (Rs 0.12/gram, Rs
  120,000/ton). This is what "Problem 2" needed and didn't exist before —
  everything previously only converted *into* the base unit, never back
  out of it.

Both round-trip exactly (`to_gram` then back `to_kg` returns the original
number, verified by test) and never store the derived/rounded value
anywhere — every call recomputes fresh from the canonical base-unit price.

## 5. How are purchase quantities converted?

Unchanged from the previous fix: `convert_to_item_unit()` converts a
`PurchaseItem`'s quantity (in its own `unit`) into the item's base unit
right before it's handed to `inventory_services.receive_stock()`. Nothing
about this fix touched that flow — it was already correct.

## 6. How are sale quantities converted?

Also unchanged — same `convert_to_item_unit()`, same conversion point
(right before `issue_stock`/`return_stock_from_customer`), already correct
from the previous fix.

## 7. How is inventory cost calculated?

Unchanged calculation, wider storage. `recalculate_purchase_totals` still
computes `(quantity × rate + allocated transport/other charges) ÷
quantity` per line — now quantized to 6dp instead of 2dp before it's used
as the incoming cost for `receive_stock()`'s weighted-average blend into
`Stock.average_cost`. The **live preview** shown while filling out a
Purchase form (new, informational only) mirrors this exact same formula in
JavaScript so what a person sees while typing matches what gets saved —
but the number that's actually saved always comes from the server-side
Decimal calculation on submit, never the client-side preview.

## 8. How is selling price calculated separately from inventory cost?

They were never conflated, and this fix keeps them structurally separate:

- **Selling price** (`SalesItem.rate`) is, and remains, whatever the
  person types for that specific line, already denominated in whichever
  unit they picked for that line — no conversion needed for storage, since
  the architecture has always stored a line's own rate in its own unit.
- **Inventory cost basis** is a brand new, purely informational live
  preview in the Sale form — computed client-side from the item's current
  `average_cost` via `convert_price_from_item_unit`'s frontend mirror,
  shown directly under the Quantity field, visually distinct (italic,
  muted) from the Rate field the person is actually typing into. It is
  never sent to the backend, never stored, and has no bearing on what the
  sale actually records — matching your explicit instruction not to touch
  Profit & Loss (COGS/margin calculation), since this is a cost-basis
  *preview*, not a profit calculation.

## 9. How are transport/other charges allocated?

Unchanged (already correct before this fix, verified): proportional to
each line's own base value (`quantity × rate − discount + tax`) relative
to the purchase's total base value, with the **last line absorbing
whatever rounding remainder is left** so the sum of every line's
`allocated_charges` always equals `transport_charges + other_charges`
exactly — confirmed again with a live test (`Rs 3,000 + Rs 2,000 = Rs
5,000`, and `2,972.97 + 2,027.03 = 5,000.00` exactly).

## 10. How is rounding handled?

- Backend: Decimal arithmetic throughout (already the case — no floats
  were found anywhere in the money/quantity calculation paths). Rounding
  only happens at genuine accounting boundaries: `allocated_charges`
  (2dp, real money recorded per line) and now `landed_unit_cost`/
  `average_cost`/etc. at 6dp (a deliberately generous precision, not a
  final display rounding).
- Frontend: rounding only happens at the point of display, inside
  `formatCurrency`/`formatUnitPrice` — nothing upstream of those two
  functions rounds a money value.

## 11. Which models/services/APIs were changed?

**Models / migrations** (pure precision widening, no data loss — every
existing 2dp value fits exactly in 6dp):
- `apps/inventory/models.py` — `Item.purchase_price`, `Stock.average_cost`,
  `StockMovement.unit_cost`: 2dp → 6dp.
- `apps/inventory/migrations/0007_widen_cost_precision.py` — new.
- `apps/purchases/models.py` — `PurchaseItem.landed_unit_cost`: 2dp → 6dp.
- `apps/purchases/migrations/0009_alter_purchaseitem_landed_unit_cost.py`
  — new.

**Services**
- `apps/inventory/services.py` — added `convert_price_from_item_unit`;
  no change to existing `convert_to_item_unit`/`convert_price_to_item_unit`
  logic (only benefits from the wider field precision now flowing through
  them).
- `apps/purchases/services.py` — `recalculate_purchase_totals`'s
  `landed_unit_cost` quantization changed from `0.01` to `0.000001`.

**Serializers**
- `apps/inventory/serializers.py` — `ItemDetailSerializer.get_average_cost`
  no longer pre-rounds to 2dp.

## 12. Which frontend files were changed?

- `frontend/src/utils/formatCurrency.js` — `formatCurrency` default 0dp →
  2dp; new `formatUnitPrice`.
- `frontend/src/utils/unitFamilies.js` — added `convertPriceFromItemUnit`
  and `convertPriceToItemUnit` (JS mirrors of the two backend functions,
  display-only — the backend remains authoritative for anything actually
  saved).
- `frontend/src/features/purchases/PurchaseDetailPage.jsx` — landed unit
  cost display now uses `formatUnitPrice` (shows the unit, e.g.
  "Rs 90.41/kg", not a bare number).
- `frontend/src/features/purchases/PurchaseFormPage.jsx`/`.css` — new live,
  informational landed-cost-per-item-unit preview shown under each line's
  total while entering a purchase.
- `frontend/src/features/sales/SalesOrderFormPage.jsx`/`.css` — new live,
  informational inventory-cost-basis preview shown under each line's
  quantity; Rate column now labeled "Rate (Rs/unit)" with a live "per
  {unit}" hint, so the price's unit is never ambiguous.

## 13. What test cases were performed?

Same throwaway SQLite verification environment as before (still no
`requirements.txt`/`.env`/Postgres in the handover materials).

- `manage.py check` — clean. `manage.py makemigrations --check` — no
  drift, confirming the two new migrations exactly match the model state.
- Full `migrate` on a clean database — all migrations, including the two
  new ones, apply cleanly.
- **Regression**: all 25 tests from the two previous fixes (TON→KG
  conversion + measurement families) re-run completely unmodified — all
  still pass.
- **New tests** (4), added to `apps/inventory/tests.py`:
  - `test_price_conversion_from_base_unit` — the fix brief's exact
    numbers: Rs 120/KG → Rs 0.12/GRAM and Rs 120,000/TON; Rs 120.15/KG →
    Rs 0.12015/GRAM and Rs 120,150/TON (precision preserved exactly, not
    approximated).
  - `test_price_conversion_round_trips_to_the_same_value` — converting a
    price out to GRAM and back to KG lands on exactly the original number.
  - `test_sale_test_case_500_gram_cost_basis` — the brief's own "SALE
    TEST": a real Purchase→Inventory flow at Rs 120.15/KG, then a 500 GRAM
    cost-basis calculation matching the expected Rs 60.075 exactly.
  - `test_selling_price_test_case_ton_sale` — the brief's own "TON SALE"
    test: Rs 100,000/TON converted for a 2 KG sale, matching the expected
    Rs 100/KG and Rs 200 total exactly.
- Manually verified against the brief's own worked example live in a real
  database (Copper 300kg@Rs2200 + Rubber 5000kg@Rs90, transport Rs3,000 +
  other Rs2,000): landed costs came out to **Rs 2,209.9099/kg** (Copper)
  and **Rs 90.405406/kg** (Rubber) — matching the brief's expected
  ~Rs 2,209.91 and ~Rs 90.4054 — with allocated charges summing to exactly
  Rs 5,000.00.
- Frontend: `npm install && vite build` — builds clean with all the above
  changes included.

## 14. Confirm Profit & Loss was NOT implemented/redesigned

Confirmed. No P&L-related code exists anywhere in the codebase at the
start or end of this task (it was built then fully reverted in an earlier
task, at your instruction) — there was nothing to touch, leave alone, or
conflict with. The new "inventory cost basis" preview added to the Sale
form is explicitly a **display-only estimate**, not a COGS/profit
calculation — it isn't saved, isn't returned by any sale-creation
endpoint, and has no connection to any profit/loss logic.

## Remaining issues / not done

- The Purchase form's live landed-cost preview is a **client-side
  approximation** using plain JS number arithmetic (not Decimal) — fine
  for a live, non-authoritative preview, but it can differ from the
  server's exact Decimal result by a tiny fraction in edge cases with many
  lines. The real, saved figure always comes from the backend.
- Did not add a money-precision *setting* (e.g. a configurable "display 2
  vs 4 decimals" toggle in Settings) — `formatCurrency`/`formatUnitPrice`
  have sensible fixed defaults (2dp / 4dp) matching the brief's own
  examples, but aren't yet wired to a per-organization configurable
  precision if you want that later.
- Did not audit every single report/PDF/export code path for the same
  0-decimal-rounding pattern beyond confirming no other file bypasses the
  shared `formatCurrency` — anywhere that already calls `formatCurrency`
  is automatically fixed; anywhere that doesn't (none found) would need
  its own look.
