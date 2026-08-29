import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getSalesReport, downloadSalesReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const REGISTER_COLUMNS = [
  { key: "sale_number", label: "Sale #" },
  { key: "date", label: "Date", type: "date" },
  { key: "customer", label: "Customer" },
  { key: "items", label: "Items", align: "right" },
  { key: "total", label: "Total", type: "currency", align: "right" },
  { key: "paid", label: "Paid", type: "currency", align: "right" },
  { key: "outstanding", label: "Outstanding", type: "currency", align: "right" },
  { key: "status", label: "Status" },
  { key: "payment_status", label: "Payment Status" },
];

export default function SalesReportPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getSalesReport(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Sales Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Sales Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Sales Report</h1>
          <p className="reports-page__subtitle">Sales register, top customers/items, and payment breakdown</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadSalesReport(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Total Sales" value={summary.total_sales} accent="primary" />
            <StatCard label="Number of Sales" value={summary.number_of_sales} isCount accent="accent" />
            <StatCard label="Paid" value={summary.paid_sales} isCount accent="success" />
            <StatCard label="Partially Paid" value={summary.partially_paid_sales} isCount accent="warning" />
            <StatCard label="Unpaid" value={summary.unpaid_sales} isCount accent="danger" />
            <StatCard label="Overdue" value={summary.overdue_sales} isCount accent="danger" />
            <StatCard label="Returned Amount" value={summary.returned_amount} accent="danger" />
            <StatCard label="Net Sales" value={summary.net_sales} accent="success" />
          </div>

          <div className="reports-section">
            <div className="reports-section__header">
              <h2 className="reports-section__title">Top Customers</h2>
            </div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Customer</th><th style={{ textAlign: "right" }}>Sales</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.top_customers.length === 0 && <tr><td colSpan={3} className="reports-page__empty">No sales for this period.</td></tr>}
                  {data.top_customers.map((row, i) => (
                    <tr key={i}>
                      <td>{row.customer}</td>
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
              <h2 className="reports-section__title">Top Selling Items</h2>
            </div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Item</th><th style={{ textAlign: "right" }}>Quantity</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.top_items.length === 0 && <tr><td colSpan={3} className="reports-page__empty">No sales for this period.</td></tr>}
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
                      <td>{row.payment_method}</td>
                      <td style={{ textAlign: "right" }}>{row.count}</td>
                      <td className="reports-table__amount" style={{ textAlign: "right" }}>{formatCurrency(row.total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <ReportTable
            title="Sales Register"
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
