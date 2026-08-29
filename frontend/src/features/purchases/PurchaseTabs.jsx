import { Link, useLocation } from "react-router-dom";
import "./PurchaseTabs.css";

const TABS = [
  { label: "Dashboard", path: "/purchases/dashboard" },
  { label: "Purchases", path: "/purchases" },
  { label: "Returns", path: "/purchases/returns" },
];

export default function PurchaseTabs() {
  const location = useLocation();

  return (
    <div className="purchase-tabs" role="tablist" aria-label="Purchases sections">
      {TABS.map((tab) => {
        const isActive = location.pathname === tab.path;
        return (
          <Link
            key={tab.path}
            to={tab.path}
            role="tab"
            aria-selected={isActive}
            className={`purchase-tabs__tab${isActive ? " purchase-tabs__tab--active" : ""}`}
          >
            {tab.label}
          </Link>
        );
      })}
    </div>
  );
}
