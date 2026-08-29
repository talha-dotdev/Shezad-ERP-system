import { Link, useLocation } from "react-router-dom";
import "./KhataTabs.css";

const TABS = [
  { label: "Dashboard", path: "/khata" },
  { label: "Customer Khata", path: "/khata/customers" },
  { label: "Supplier Khata", path: "/khata/suppliers" },
  { label: "Employee Khata", path: "/employees/salary" },
  { label: "Loans", path: "/khata/loans" },
  { label: "Payments", path: "/khata/payments" },
  { label: "Adjustments", path: "/khata/adjustments" },
  { label: "Transactions", path: "/khata/transactions" },
];

export default function KhataTabs() {
  const location = useLocation();

  return (
    <div className="khata-tabs" role="tablist" aria-label="Khata sections">
      {TABS.map((tab) => {
        const isActive =
          tab.path === "/khata" ? location.pathname === "/khata" : location.pathname.startsWith(tab.path);
        return (
          <Link
            key={tab.path}
            to={tab.path}
            role="tab"
            aria-selected={isActive}
            className={`khata-tabs__tab${isActive ? " khata-tabs__tab--active" : ""}`}
          >
            {tab.label}
          </Link>
        );
      })}
    </div>
  );
}
