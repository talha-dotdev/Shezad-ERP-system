import { NavLink } from "react-router-dom";
import "./SalesTabs.css";

/**
 * Sub-navigation between Sales' own pages (Dashboard / Orders /
 * Returns) — same reasoning as apps/inventory/InventoryTabs.jsx: the
 * main Sidebar is a flat list with no submenu concept, so this is a
 * small local tab strip instead, one level up from the in-page filter
 * tabs already used on the Orders list.
 */
const TABS = [
  { to: "/sales", label: "Dashboard", end: true },
  { to: "/sales/orders", label: "Orders" },
  { to: "/sales/returns", label: "Returns" },
];

export default function SalesTabs() {
  return (
    <nav className="sales-tabs" aria-label="Sales sections">
      {TABS.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.end}
          className={({ isActive }) => `sales-tabs__link${isActive ? " sales-tabs__link--active" : ""}`}
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
