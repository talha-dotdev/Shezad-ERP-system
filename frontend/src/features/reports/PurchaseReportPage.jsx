import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getPurchaseReport, downloadPurchaseReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const REGISTER_COLUMNS = [
  { key: "purchase_number", label: "Purchase #" },
  { key: "date", label: "Date", type: "date" },
  { key: "supplier", label: "Supplier" },
  { key: "items", label: "Items", align: "right" },
  { key: "total", label: "Total", type: "currency", align: "right" },
  { key: "paid", label: "Paid", type: "currency", align: "right" },
  { key: "outstanding", label: "Outstanding", type: "currency", align: "right" },
  { key: "status", label: "Status" },
  { key: "payment_status", label: "Payment Status" },
];

export default function PurchaseReportPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getPurchaseReport(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Purchase Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Purchase Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Purchase Report</h1>
          <p className="reports-page__subtitle">Purchase register, top suppliers/items, and payment breakdown</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadPurchaseReport(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Total Purchases" value={summary.total_purchases} accent="primary" />
            <StatCard label="Number of Purchases" value={summary.number_of_purchases} isCount accent="accent" />
            <StatCard label="Paid" value={summary.paid_purchases} isCount accent="success" />
            <StatCard label="Partially Paid" value={summary.partially_paid_purchases} isCount accent="warning" />
            <StatCard label="Unpaid" value={summary.unpaid_purchases} isCount accent="danger" />
            <StatCard label="Outstanding Payable" value={summary.outstanding_supplier_payable} accent="warning" />
            <StatCard label="Returned Amount" value={summary.returned_amount} accent="danger" />
            <StatCard label="Net Purchases" value={summary.net_purchases} accent="success" />
          </div>

          <div className="reports-section">
            <div className="reports-section__header">
              <h2 className="reports-section__title">Top Suppliers</h2>
            </div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Supplier</th><th style={{ textAlign: "right" }}>Purchases</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.top_suppliers.length === 0 && <tr><td colSpan={3} className="reports-page__empty">No purchases for this period.</td></tr>}
                  {data.top_suppliers.map((row, i) => (
                    <tr key={i}>
                      <td>{row.supplier}</td>
                      <td style={{ textAlign: "right" }}>{row.count}</td>
                      <td className="reports-table__amount" style={{ textAlign: "right" }}>{formatCurrency(row.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="reports-section">
            <div className="reports-section__header">
              <h2 className="reports-section__title">Top Purchased Items</h2>
            </div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Item</th><th style={{ textAlign: "right" }}>Quantity</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.top_items.length === 0 && <tr><td colSpan={3} className="reports-page__empty">No purchases for this period.</td></tr>}
                  {data.top_items.map((row, i) => (
                    <tr key={i}>
                      <td>{row.item}</td>
                      <td style={{ textAlign: "right" }}>{row.quantity}</td>
                      <td className="reports-table__amount" style={{ textAlign: "right" }}>{formatCurrency(row.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="reports-section">
            <div className="reports-section__header">
              <h2 className="reports-section__title">Payment Method Breakdown</h2>
            </div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Method</th><th style={{ textAlign: "right" }}>Count</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.payment_method_breakdown.length === 0 && <tr><td colSpan={3} className="reports-page__empty">No payments for this period.</td></tr>}
                  {data.payment_method_breakdown.map((row, i) => (
                    <tr key={i}>
                      <td>{row.method}</td>
                      <td style={{ textAlign: "right" }}>{row.count}</td>
                      <td className="reports-table__amount" style={{ textAlign: "right" }}>{formatCurrency(row.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <ReportTable
            title="Purchase Register"
            columns={REGISTER_COLUMNS}
            rows={data.register}
            truncated={data.register_truncated}
          />
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
