import { useState } from "react";

const RANGE_LABELS = {
  today: "Today",
  yesterday: "Yesterday",
  this_week: "This Week",
  this_month: "This Month",
  previous_month: "Previous Month",
  this_year: "This Year",
  custom: "Custom Range",
};

/**
 * Shared date-range state for every Reports page — one hook instead of
 * nine pages each reinventing the same dateRange/dateFrom/dateTo state
 * and the same "only send date_from/date_to when range is custom"
 * param-building logic.
 */
export default function useReportDateRange(initialRange = "this_month") {
  const [dateRange, setDateRange] = useState(initialRange);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const params = {
    date_range: dateRange,
    date_from: dateRange === "custom" ? dateFrom || undefined : undefined,
    date_to: dateRange === "custom" ? dateTo || undefined : undefined,
  };

  const label = dateRange === "custom"
    ? [dateFrom, dateTo].filter(Boolean).join(" to ") || "Custom Range"
    : RANGE_LABELS[dateRange] || dateRange;

  return { dateRange, setDateRange, dateFrom, setDateFrom, dateTo, setDateTo, params, label };
}
