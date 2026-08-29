/**
 * Shared formatting helpers. Centralized here so every KPI card, table,
 * and chart label formats numbers identically instead of each component
 * inventing its own toLocaleString() call.
 */

// Pre-handover fix — Problem 1: landed cost / any money value with real
// decimal precision was being silently rounded to whole Rupees by every
// caller of formatCurrency, because this one function used
// maximumFractionDigits: 0. Rs 90.4054/kg became "Rs 90" everywhere in
// the app, not just in one place — this was the actual root cause (not
// a backend bug; the backend was already computing/storing the correct
// number, see apps.purchases.services.recalculate_purchase_totals and
// apps.inventory.models.Stock.average_cost).
//
// Default is now standard 2-decimal financial rounding (Rs 90.41), not
// 0. `decimals` is overridable for the rarer case a caller genuinely
// needs more precision preserved in the display itself (e.g. a very
// small per-base-unit price like Rs/gram, where 2dp could legitimately
// display as Rs 0.00 for a real, nonzero cost) — see formatUnitPrice
// below, which is the preferred helper for any *per-unit* price display
// specifically, so individual pages don't have to remember to pass a
// higher decimals value themselves.
export function formatCurrency(amount, currency = "PKR", decimals = 2) {
  if (amount === null || amount === undefined) return "—";
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency,
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(amount);
}

// Pre-handover fix — unit-aware pricing. The standard way to display
// any "Rs X.XX / unit" value anywhere in the app (landed cost per kg,
// inventory cost basis per gram, equivalent selling price per ton,
// ...) — always shows the unit alongside the price (module brief:
// "avoid ambiguous fields such as 'Price: Rs 150' without indicating
// Rs 150/KG") and uses more decimal places than a plain total, since a
// per-base-unit price is exactly where 2dp most often isn't enough to
// show a real, nonzero value (Rs 0.12/GRAM needs 2dp; Rs 0.001/GRAM on
// a very cheap bulk item would round away to Rs 0.00 at 2dp — 4dp is a
// reasonable default that comfortably covers the GRAM/ML/CM cases in
// the fix brief's own examples without needing per-call tuning).
export function formatUnitPrice(amount, unitLabel, currency = "PKR", decimals = 4) {
  if (amount === null || amount === undefined) return "—";
  const formatted = new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: decimals,
  }).format(amount);
  return unitLabel ? `${formatted}/${unitLabel}` : formatted;
}

export function formatCompactNumber(amount) {
  if (amount === null || amount === undefined) return "—";
  return new Intl.NumberFormat("en-PK", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(amount);
}

export function formatDate(dateInput, options = { day: "numeric", month: "short", year: "numeric" }) {
  const date = dateInput instanceof Date ? dateInput : new Date(dateInput);
  return new Intl.DateTimeFormat("en-PK", options).format(date);
}
