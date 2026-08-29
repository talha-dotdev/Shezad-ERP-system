import { NavLink } from "react-router-dom";
import "./EmployeesTabs.css";

/**
 * Sub-navigation between Employees' own pages (Employees / Attendance /
 * Departments / Designations) — same pattern/rationale as
 * apps/inventory's InventoryTabs.jsx: the main Sidebar is a flat list
 * with no submenu concept, so this is a small, local tab strip one
 * level up instead of new nav infrastructure.
 */
const TABS = [
  { to: "/employees", label: "Employees", end: true },
  { to: "/employees/attendance", label: "Attendance" },
  { to: "/employees/salary", label: "Salary / Khata" },
  { to: "/employees/departments", label: "Departments" },
  { to: "/employees/designations", label: "Designations" },
];

export default function EmployeesTabs() {
  return (
    <nav className="employees-tabs" aria-label="Employees sections">
      {TABS.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.end}
          className={({ isActive }) => `employees-tabs__link${isActive ? " employees-tabs__link--active" : ""}`}
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
