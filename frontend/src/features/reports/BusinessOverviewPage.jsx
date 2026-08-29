import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getBusinessOverview, downloadBusinessOverview } from "../../api/reportsService.js";
import "./ReportsShared.css";

export default function BusinessOverviewPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getBusinessOverview(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Business Overview.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Business Overview" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Business Overview</h1>
          <p className="reports-page__subtitle">
            Real-time snapshot of sales, purchases, receivables, payables, and cash movement
          </p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadBusinessOverview(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}

      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Total Sales" value={data.total_sales} accent="primary" />
            <StatCard label="Total Purchases" value={data.total_purchases} accent="accent" />
            <StatCard label="Sales Returns" value={data.sales_returns} accent="danger" />
            <StatCard label="Purchase Returns" value={data.purchase_returns} accent="danger" />
            <StatCard label="Net Sales" value={data.net_sales} accent="success" />
            <StatCard label="Net Purchases" value={data.net_purchases} accent="success" />
          </div>

          <div className="reports-kpi-grid">
            <StatCard label="Customer Receivables" value={data.customer_receivables} accent="success" />
            <StatCard label="Supplier Payables" value={data.supplier_payables} accent="warning" />
            <StatCard label="Employee Payables" value={data.employee_payables} accent="warning" />
            <StatCard label="Loans Receivable" value={data.outstanding_loans_receivable} accent="success" />
            <StatCard label="Loans Payable" value={data.outstanding_loans_payable} accent="warning" />
          </div>

          <div className="reports-kpi-grid">
            <StatCard label="Total Payments Received" value={data.total_payments_received} accent="success" />
            <StatCard label="Total Payments Made" value={data.total_payments_made} accent="warning" />
            <StatCard label="Cash Received" value={data.cash_received} accent="primary" />
            <StatCard label="Cash Paid" value={data.cash_paid} accent="primary" />
            <StatCard label="Bank Received" value={data.bank_received} accent="violet" />
            <StatCard label="Bank Paid" value={data.bank_paid} accent="violet" />
          </div>

          {data.gross_profit === null && (
            <p className="reports-page__empty" style={{ textAlign: "left" }}>
              Gross Profit / Margin: {data.gross_profit_note}
            </p>
          )}
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
