/**
 * Shared formatting helpers. Centralized here so every KPI card, table,
 * and chart label formats numbers identically instead of each component
 * inventing its own toLocaleString() call.
 */

export function formatCurrency(amount, currency = "PKR") {
  if (amount === null || amount === undefined) return "—";
  return new Intl.NumberFormat("en-PK", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(amount);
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
