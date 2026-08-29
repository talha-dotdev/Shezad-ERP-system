import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../../context/AuthContext.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getSalesDashboard } from "../../api/salesService.js";
import { getPurchaseDashboard } from "../../api/purchasesService.js";
import { getKhataDashboard, listKhataTransactions } from "../../api/khataService.js";
import { getInventoryOverview, listItems } from "../../api/inventoryService.js";
import { getSalesReport, getPurchaseReport } from "../../api/reportsService.js";
import { listAuditLogs } from "../../api/coreService.js";

/**
 * Integration phase — main Dashboard (module brief Section 15-19).
 *
 * Every value here comes from an existing module's own dashboard/report
 * endpoint (apps.sales/apps.purchases's `dashboard` actions, apps.khata's
 * summary, apps.inventory's `overview`, apps.reports's registers, and
 * apps.core's audit log) — nothing is computed twice and nothing is
 * fabricated. Each section is independently permission-gated with
 * hasPermission() and independently allowed to fail (Promise.allSettled)
 * so a user missing one permission (e.g. no `reports.view`) still sees
 * every other section rather than the whole Dashboard erroring out.
 */

const ZERO = 0;

function isoDaysAgo(n) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  return d.toISOString().slice(0, 10);
}

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function shortDayLabel(dateStr) {
  return new Date(dateStr).toLocaleDateString("en-PK", { weekday: "short" });
}

/** Groups a report's flat `register` (each row has a `date` and a total
 * field) into per-day totals for the last `days` calendar days, oldest
 * first — the same rows the Sales/Purchase Report page already shows,
 * just bucketed for a sparkline instead of a register table. */
function dailyTrendFromRegister(register, totalField, days) {
  const buckets = new Map();
  for (let i = days - 1; i >= 0; i -= 1) {
    buckets.set(isoDaysAgo(i), 0);
  }
  for (const row of register || []) {
    const key = String(row.date).slice(0, 10);
    if (buckets.has(key)) {
      buckets.set(key, buckets.get(key) + Number(row[totalField] || 0));
    }
  }
  return Array.from(buckets.entries()).map(([date, value]) => ({
    label: shortDayLabel(date),
    value,
  }));
}

/** Groups the same register into 4 trailing 7-day buckets (oldest
 * first) for the monthly revenue trend. */
function weeklyTrendFromRegister(register, totalField, weeks) {
  const buckets = Array.from({ length: weeks }, (_, i) => ({
    label: `Wk ${i + 1}`,
    start: isoDaysAgo((weeks - i) * 7 - 1),
    end: isoDaysAgo((weeks - 1 - i) * 7),
    value: 0,
  }));
  for (const row of register || []) {
    const key = String(row.date).slice(0, 10);
    const bucket = buckets.find((b) => key >= b.start && key <= b.end);
    if (bucket) bucket.value += Number(row[totalField] || 0);
  }
  return buckets.map(({ label, value }) => ({ label, value }));
}

function mapTransaction(row) {
  const amount = Number(row.debit || 0) - Number(row.credit || 0);
  let status = "Credit";
  if (row.type === "Payment Received" || row.type === "Payment" || String(row.type).includes("Payment")) {
    status = "Paid";
  } else if (String(row.type).toLowerCase().includes("return") || String(row.type).toLowerCase().includes("refund")) {
    status = "Partial";
  }
  return {
    id: row.reference || row.source_id,
    // React-list key only — never rendered. `row.reference` (e.g.
    // "PUR-2026-0006", used for `id` above) is a human-readable document
    // number, not a unique row identifier: apps.khata.services'
    // statement builders emit a separate "Purchase" row (source:
    // "purchase_order", source_id = the PurchaseOrder's own id) and a
    // separate "Payment to Supplier" row (source: "purchase_payment",
    // source_id = the PurchasePayment's own id) for the same purchase,
    // and both carry that same purchase_number as `reference` — so two
    // different rows in this merged feed can and do share one
    // `reference`. Every row from every statement builder (customer,
    // supplier, employee, loan) always sets both `source` (which table
    // it came from) and `source_id` (that row's real DB id), and that
    // pair is what's actually unique across the whole feed — matching
    // KhataTransactionsView, which itself merges four independent
    // per-account statements with no shared numbering between them.
    key: row.source && row.source_id != null ? `${row.source}-${row.source_id}` : null,
    type: row.type,
    party: row.account,
    date: row.date,
    amount: Math.abs(amount),
    status,
  };
}

function mapActivity(row) {
  const verb = {
    CREATE: "created",
    UPDATE: "updated",
    CANCEL: "cancelled",
    ADJUST: "adjusted",
  }[row.action_type] || row.action_type?.toLowerCase() || "acted on";
  const entity = (row.entity_table || "").replace(/_/g, " ");
  return {
    id: row.id,
    actor: row.actor_name || "System",
    action: `${verb} a ${entity} record`.replace(/\s+/g, " ").trim(),
    timestamp: new Date(row.created_at).toLocaleString("en-PK", {
      day: "numeric",
      month: "short",
      hour: "numeric",
      minute: "2-digit",
    }),
  };
}

const initialState = {
  isLoading: true,
  error: "",
  kpis: [],
  charts: { salesTrend: [], purchasesTrend: [], revenueTrend: [], inventoryByItem: [] },
  inventorySummary: { totalMaterials: 0, lowStockItems: 0, warehouseValue: 0 },
  recentTransactions: [],
  recentActivity: [],
  alerts: [],
};

export function useDashboardData() {
  const { hasPermission } = useAuth();
  const [state, setState] = useState(initialState);

  const load = useCallback(async () => {
    setState((prev) => ({ ...prev, isLoading: true, error: "" }));

    const canSales = hasPermission("sale.view");
    const canPurchases = hasPermission("purchase.view");
    const canKhata = hasPermission("khata.view");
    const canInventory = hasPermission("inventory.view");
    const canReports = hasPermission("reports.view");

    const [
      salesRes,
      purchaseRes,
      khataRes,
      inventoryRes,
      lowStockRes,
      transactionsRes,
      salesReportRes,
      purchaseReportRes,
      activityRes,
    ] = await Promise.allSettled([
      canSales ? getSalesDashboard() : Promise.resolve(null),
      canPurchases ? getPurchaseDashboard() : Promise.resolve(null),
      canKhata ? getKhataDashboard() : Promise.resolve(null),
      canInventory ? getInventoryOverview() : Promise.resolve(null),
      canInventory ? listItems({ stock_status: "low_stock", page_size: 5 }) : Promise.resolve(null),
      canKhata ? listKhataTransactions({ page_size: 6 }) : Promise.resolve(null),
      canReports && canSales
        ? getSalesReport({ date_from: isoDaysAgo(27), date_to: todayIso() })
        : Promise.resolve(null),
      canReports && canPurchases
        ? getPurchaseReport({ date_from: isoDaysAgo(27), date_to: todayIso() })
        : Promise.resolve(null),
      listAuditLogs({ page_size: 6 }).catch(() => null),
    ]);

    const sales = salesRes.status === "fulfilled" ? salesRes.value : null;
    const purchase = purchaseRes.status === "fulfilled" ? purchaseRes.value : null;
    const khata = khataRes.status === "fulfilled" ? khataRes.value : null;
    const inventory = inventoryRes.status === "fulfilled" ? inventoryRes.value : null;
    const lowStock = lowStockRes.status === "fulfilled" ? lowStockRes.value : null;
    const transactions = transactionsRes.status === "fulfilled" ? transactionsRes.value : null;
    const salesReport = salesReportRes.status === "fulfilled" ? salesReportRes.value : null;
    const purchaseReport = purchaseReportRes.status === "fulfilled" ? purchaseReportRes.value : null;
    const activity = activityRes.status === "fulfilled" ? activityRes.value : null;

    const kpis = [
      sales && { id: "today-sales", label: "Today's Sales", value: sales.today_sales_total, icon: "sales" },
      purchase && {
        id: "today-purchases",
        label: "Today's Purchases",
        value: purchase.today_purchases_total,
        icon: "purchases",
      },
      inventory && {
        id: "inventory-value",
        label: "Inventory Value",
        value: inventory.inventory_value,
        icon: "inventory",
      },
      khata && {
        id: "cash-balance",
        label: "Cash Received Today",
        value: khata.today_received,
        icon: "cash",
      },
      khata && {
        id: "total-receivable",
        label: "Total Receivable",
        value: khata.outstanding_receivables,
        icon: "receivable",
      },
      khata && {
        id: "total-payable",
        label: "Total Payable",
        value: khata.outstanding_payables,
        icon: "payable",
      },
      sales && {
        id: "outstanding-sales",
        label: "Outstanding Sales Balance",
        value: sales.outstanding_balance,
        icon: "profit",
      },
      sales && {
        id: "monthly-revenue",
        label: "This Month's Sales",
        value: sales.month_sales_total,
        icon: "revenue",
      },
    ]
      .filter(Boolean)
      .map((kpi) => ({ ...kpi, value: Number(kpi.value) || ZERO, change: 0, trend: "neutral" }));

    const charts = {
      salesTrend: salesReport ? dailyTrendFromRegister(salesReport.register, "total", 7) : [],
      purchasesTrend: purchaseReport ? dailyTrendFromRegister(purchaseReport.register, "total", 7) : [],
      revenueTrend: salesReport ? weeklyTrendFromRegister(salesReport.register, "total", 4) : [],
      // Same inventory.top_items_breakdown the /inventory overview action
      // now returns (real Stock-quantity aggregation grouped by item —
      // top 5 items by on-hand quantity plus one "Others" slice for the
      // rest) — just handed straight to the donut.
      inventoryByItem: inventory?.top_items_breakdown
        ? inventory.top_items_breakdown.map((row) => ({ label: row.name, value: Number(row.quantity) || 0 }))
        : [],
    };

    const inventorySummary = inventory
      ? {
          totalMaterials: inventory.total_items || 0,
          lowStockItems: inventory.low_stock_items || 0,
          warehouseValue: Number(inventory.inventory_value) || 0,
        }
      : initialState.inventorySummary;

    const recentTransactions = transactions?.results
      ? transactions.results.slice(0, 6).map(mapTransaction)
      : [];

    const recentActivity = activity?.results ? activity.results.slice(0, 6).map(mapActivity) : [];

    const alerts = [];
    if (lowStock?.results?.length) {
      for (const item of lowStock.results.slice(0, 4)) {
        alerts.push({
          id: `low-stock-${item.id}`,
          type: "Low Stock",
          message: `${item.name} is at or below its reorder level.`,
          severity: "warning",
        });
      }
    }
    if (khata && Number(khata.outstanding_payables) > 0) {
      alerts.push({
        id: "payables-due",
        type: "Payables Due",
        message: `Outstanding payables total is ${khata.outstanding_payables}.`,
        severity: "info",
      });
    }

    const failures = [salesRes, purchaseRes, khataRes, inventoryRes].filter((r) => r.status === "rejected");
    const error = failures.length
      ? getApiErrorMessage(failures[0].reason, "Some dashboard data couldn't be loaded.")
      : "";

    setState({
      isLoading: false,
      error,
      kpis,
      charts,
      inventorySummary,
      recentTransactions,
      recentActivity,
      alerts,
    });
  }, [hasPermission]);

  useEffect(() => {
    load();
  }, [load]);

  return { ...state, refresh: load };
}
