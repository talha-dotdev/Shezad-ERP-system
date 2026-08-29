import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getReturnsAdjustmentsReport, downloadReturnsAdjustmentsReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const SALES_RETURN_COLUMNS = [
  { key: "return_number", label: "Return #" }, { key: "date", label: "Date", type: "date" }, { key: "customer", label: "Customer" },
  { key: "items", label: "Items", align: "right" }, { key: "quantity", label: "Quantity", align: "right" },
  { key: "amount", label: "Amount", type: "currency", align: "right" }, { key: "reason", label: "Reason", type: "wrap" }, { key: "status", label: "Status" },
];
const PURCHASE_RETURN_COLUMNS = [
  { key: "return_number", label: "Return #" }, { key: "date", label: "Date", type: "date" }, { key: "supplier", label: "Supplier" },
  { key: "items", label: "Items", align: "right" }, { key: "quantity", label: "Quantity", align: "right" },
  { key: "amount", label: "Amount", type: "currency", align: "right" }, { key: "reason", label: "Reason", type: "wrap" }, { key: "status", label: "Status" },
];
const ADJUSTMENT_COLUMNS = [
  { key: "date", label: "Date", type: "date" }, { key: "type", label: "Type" }, { key: "entity", label: "Entity" },
  { key: "amount", label: "Amount", type: "currency", align: "right" }, { key: "reason", label: "Reason", type: "wrap" },
  { key: "created_by", label: "Created By" }, { key: "status", label: "Status" },
];

export default function ReturnsAdjustmentsReportPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getReturnsAdjustmentsReport(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Returns & Adjustments Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Returns & Adjustments Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Returns &amp; Adjustments Report</h1>
          <p className="reports-page__subtitle">Sales returns, purchase returns, and Khata adjustments in one place</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadReturnsAdjustmentsReport(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Sales Returns Total" value={summary.sales_returns_total} accent="danger" />
            <StatCard label="Purchase Returns Total" value={summary.purchase_returns_total} accent="danger" />
            <StatCard label="Adjustments Total" value={summary.adjustments_total} accent="warning" />
          </div>

          <ReportTable title="Sales Returns" columns={SALES_RETURN_COLUMNS} rows={data.sales_returns} emptyMessage="No sales returns for this period." />
          <ReportTable title="Purchase Returns" columns={PURCHASE_RETURN_COLUMNS} rows={data.purchase_returns} emptyMessage="No purchase returns for this period." />
          <ReportTable title="Adjustments" columns={ADJUSTMENT_COLUMNS} rows={data.adjustments} emptyMessage="No adjustments for this period." />
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
