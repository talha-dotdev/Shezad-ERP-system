import { Link, useLocation } from "react-router-dom";
import "./ReportsTabs.css";

const TABS = [
  { label: "Business Overview", path: "/reports" },
  { label: "Sales", path: "/reports/sales" },
  { label: "Purchases", path: "/reports/purchases" },
  { label: "Inventory", path: "/reports/inventory" },
  { label: "Employees", path: "/reports/employees" },
  { label: "Khata", path: "/reports/khata" },
  { label: "Payments", path: "/reports/payments" },
  { label: "Returns & Adjustments", path: "/reports/returns-adjustments" },
  { label: "Statements", path: "/reports/statements" },
];

export default function ReportsTabs() {
  const location = useLocation();

  return (
    <div className="reports-tabs" role="tablist" aria-label="Reports sections">
      {TABS.map((tab) => {
        const isActive =
          tab.path === "/reports" ? location.pathname === "/reports" : location.pathname.startsWith(tab.path);
        return (
          <Link
            key={tab.path}
            to={tab.path}
            role="tab"
            aria-selected={isActive}
            className={`reports-tabs__tab${isActive ? " reports-tabs__tab--active" : ""}`}
          >
            {tab.label}
          </Link>
        );
      })}
    </div>
  );
}
