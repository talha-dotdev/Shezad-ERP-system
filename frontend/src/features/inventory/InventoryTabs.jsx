import { NavLink } from "react-router-dom";
import "./InventoryTabs.css";

/**
 * Sub-navigation between Inventory's own pages (Overview / Items /
 * Stock / Movements). The main Sidebar (components/layout/Sidebar.jsx)
 * is a flat list with no submenu concept, and adding one there would be
 * new nav infrastructure well beyond what Phase 2 needs — so this is a
 * small, local tab strip instead, same idea as the segmented
 * status/type filter tabs already used inside these pages, just one
 * level up (page-to-page instead of filter-to-filter).
 */
const TABS = [
  { to: "/inventory", label: "Overview", end: true },
  { to: "/inventory/items", label: "Items" },
  { to: "/inventory/stock", label: "Stock" },
  { to: "/inventory/warehouses", label: "Warehouses" },
  { to: "/inventory/movements", label: "Movements" },
  { to: "/inventory/transfers", label: "Transfers" },
];

export default function InventoryTabs() {
  return (
    <nav className="inventory-tabs" aria-label="Inventory sections">
      {TABS.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.end}
          className={({ isActive }) => `inventory-tabs__link${isActive ? " inventory-tabs__link--active" : ""}`}
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
