/**
 * Dashboard data source (Phase 2).
 *
 * This is the ONLY place this data lives. Every dashboard component
 * imports from here rather than hardcoding numbers inline — when real
 * API integration happens, this file is what gets replaced by service
 * calls; the components themselves don't change.
 *
 * Values are zeroed / empty on purpose: this is a real business with no
 * transaction history yet, so the dashboard should honestly show "no
 * data" rather than invented sales/customers/activity. Each component
 * that reads from here renders a proper empty state for the zero/empty
 * case rather than a blank or broken layout.
 */

export const kpiData = [
  { id: "today-sales", label: "Today's Sales", value: 0, change: 0, trend: "neutral", icon: "sales" },
  { id: "today-purchases", label: "Today's Purchases", value: 0, change: 0, trend: "neutral", icon: "purchases" },
  { id: "inventory-value", label: "Inventory Value", value: 0, change: 0, trend: "neutral", icon: "inventory" },
  { id: "cash-balance", label: "Cash Balance", value: 0, change: 0, trend: "neutral", icon: "cash" },
  { id: "total-receivable", label: "Total Receivable", value: 0, change: 0, trend: "neutral", icon: "receivable" },
  { id: "total-payable", label: "Total Payable", value: 0, change: 0, trend: "neutral", icon: "payable" },
  { id: "today-profit", label: "Today's Profit", value: 0, change: 0, trend: "neutral", icon: "profit" },
  { id: "monthly-revenue", label: "Monthly Revenue", value: 0, change: 0, trend: "neutral", icon: "revenue" },
];

export const quickActions = [
  { id: "new-purchase", label: "New Purchase", icon: "purchases" },
  { id: "new-sale", label: "New Sale", icon: "sales" },
  { id: "add-customer", label: "Add Customer", icon: "customers" },
  { id: "add-supplier", label: "Add Supplier", icon: "suppliers" },
  { id: "record-payment", label: "Record Payment", icon: "payment" },
  { id: "inventory-adjustment", label: "Inventory Adjustment", icon: "adjustment" },
];

/** No history yet — empty series. ChartPlaceholder renders an empty state for these. */
export const chartsData = {
  salesTrend: [],
  purchasesTrend: [],
  revenueTrend: [],
};

export const inventorySummary = {
  totalMaterials: 0,
  lowStockItems: 0,
  warehouseValue: 0,
};

export const recentTransactions = [];

export const recentActivity = [];

export const alerts = [];
