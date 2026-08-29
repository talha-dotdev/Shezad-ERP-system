import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import useCompanyBranding from "../../hooks/useCompanyBranding.js";
import "./Sidebar.css";

/**
 * Small inline stroke icons, kept in this file rather than pulling in an
 * icon library (none is installed in this project — see package.json).
 * Each is a plain 20x20 SVG so the nav list stays lightweight and
 * dependency-free.
 */
const icons = {
  dashboard: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <rect x="2.5" y="2.5" width="6.5" height="6.5" rx="1.2" />
      <rect x="11" y="2.5" width="6.5" height="4" rx="1.2" />
      <rect x="11" y="8.5" width="6.5" height="9" rx="1.2" />
      <rect x="2.5" y="11" width="6.5" height="6.5" rx="1.2" />
    </svg>
  ),
  customers: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <circle cx="7.2" cy="6.2" r="2.7" />
      <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
      <circle cx="14.3" cy="6.9" r="2.1" />
      <path d="M13 11.6c2.4.2 4.3 2.2 4.5 4.7" strokeLinecap="round" />
    </svg>
  ),
  suppliers: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M2.5 5.5h8.3v7.4H2.5z" />
      <path d="M10.8 8.3h3.6l2.6 2.6v2h-6.2" />
      <circle cx="6" cy="15.3" r="1.6" />
      <circle cx="13.6" cy="15.3" r="1.6" />
    </svg>
  ),
  inventory: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M2.8 6.2 10 2.5l7.2 3.7L10 10z" />
      <path d="M2.8 6.2v7.6L10 17.5l7.2-3.7V6.2" />
      <path d="M10 10v7.5" />
    </svg>
  ),
  employees: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <circle cx="7.2" cy="6.2" r="2.7" />
      <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
      <path d="M14 3.2v4.2M16.1 5.3H11.9" strokeLinecap="round" />
      <path d="M13 11.6c2.4.2 4.3 2.2 4.5 4.7" strokeLinecap="round" />
    </svg>
  ),
  purchases: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M3 4h2l1.3 9.2a1.6 1.6 0 0 0 1.6 1.4h6.4a1.6 1.6 0 0 0 1.6-1.3l1-6.3H6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="8.3" cy="17" r="1.1" />
      <circle cx="14.3" cy="17" r="1.1" />
      <path d="M9.5 8.2 11.8 10.5 15.2 6.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  sales: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M3 4h2l1.3 9.2a1.6 1.6 0 0 0 1.6 1.4h6.4a1.6 1.6 0 0 0 1.6-1.3l1-6.3H6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="8.3" cy="17" r="1.1" />
      <circle cx="14.3" cy="17" r="1.1" />
      <path d="M9.5 9.8 11.8 7.5 15.2 11.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  khata: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 3.2h9.4a1.6 1.6 0 0 1 1.6 1.6v11.4H5.6A1.6 1.6 0 0 1 4 14.6z" />
      <path d="M4 3.2A1.6 1.6 0 0 0 4 16.2" />
      <path d="M7 7h6M7 10h6" strokeLinecap="round" />
    </svg>
  ),
  reports: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 17V9.5M9.6 17V4.5M15.2 17v-6.8" strokeLinecap="round" />
      <path d="M2.5 17h15" strokeLinecap="round" />
    </svg>
  ),
  settings: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <circle cx="10" cy="10" r="2.6" />
      <path
        d="M10 2.8v1.9M10 15.3v1.9M17.2 10h-1.9M4.7 10H2.8M15.1 4.9l-1.3 1.3M6.2 13.8l-1.3 1.3M15.1 15.1l-1.3-1.3M6.2 6.2 4.9 4.9"
        strokeLinecap="round"
      />
    </svg>
  ),
  collapse: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M12.5 4 7 10l5.5 6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  logout: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M8 17H4.6A1.6 1.6 0 0 1 3 15.4V4.6A1.6 1.6 0 0 1 4.6 3H8" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M12.8 13.5 17 10l-4.2-3.5M17 10H7.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  security: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M10 2.5 16.5 5v4.5c0 4-2.8 6.9-6.5 8.5-3.7-1.6-6.5-4.5-6.5-8.5V5z" strokeLinejoin="round" />
      <path d="M7.2 10.1 9.3 12l3.5-4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  history: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 10a6 6 0 1 1 1.8 4.3" strokeLinecap="round" />
      <path d="M4 5.5V10h4.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10 7v3.2l2.3 1.3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
};

/**
 * Every route referenced here except /dashboard is a planned path, not a
 * built page yet — the SRS module list (Sprints 2–11) defines this order.
 * Adding the nav item now, ahead of its page, means each future sprint is
 * "build the page at this path" rather than "also remember to add nav."
 *
 * Phase 6 — `requiredPermission`, where set, gates the item on
 * AuthContext.hasPermission(code) (mirroring the backend's own
 * HasPermissionCode check for that module). Customers, Suppliers,
 * Inventory, Employees, Purchases, Sales, Khata, Reports, and now
 * Settings (Settings module Phase 1, "security.owner_settings" —
 * see apps.accounts.roles) each have a real permission catalog, so
 * they're gated.
 */
/**
 * UI-only regrouping: every item, path, and requiredPermission below is
 * unchanged from before — items are now tagged with a `group` so Sidebar
 * can render section labels (Overview / Management / Transactions /
 * Inventory / Analytics / System), matching the reference layout. No
 * route, permission, or module was added, renamed, or removed.
 */
const NAV_ITEMS = [
  { label: "Dashboard", path: "/dashboard", icon: "dashboard", group: "Overview" },
  { label: "Customers", path: "/customers", icon: "customers", requiredPermission: "customer.view", group: "Management" },
  { label: "Suppliers", path: "/suppliers", icon: "suppliers", requiredPermission: "supplier.view", group: "Management" },
  { label: "Employees", path: "/employees", icon: "employees", requiredPermission: "employee.view", group: "Management" },
  { label: "Purchases", path: "/purchases", icon: "purchases", requiredPermission: "purchase.view", group: "Transactions" },
  { label: "Sales", path: "/sales", icon: "sales", requiredPermission: "sale.view", group: "Transactions" },
  { label: "Khata", path: "/khata", icon: "khata", requiredPermission: "khata.view", group: "Transactions" },
  { label: "Inventory", path: "/inventory", icon: "inventory", requiredPermission: "inventory.view", group: "Inventory" },
  { label: "Reports", path: "/reports", icon: "reports", requiredPermission: "reports.view", group: "Analytics" },
  { label: "Settings", path: "/settings", icon: "settings", requiredPermission: "security.owner_settings", group: "System" },
];

const GROUP_ORDER = ["Overview", "Management", "Transactions", "Inventory", "Analytics", "System"];

/**
 * Reusable sidebar navigation. Purely presentational/navigational — it
 * does not know or care what any destination page renders, so it can be
 * dropped into DashboardLayout once and never touched again as Sprints
 * 2–11 add real pages behind these links.
 *
 * @param {boolean} isOpen - mobile off-canvas open state
 * @param {() => void} onNavigate - called after a nav item is clicked, so
 *   the parent layout can close the mobile drawer
 */
/**
 * Logo fix (Issue 3): shows the uploaded company logo when one exists,
 * dynamically sourced from Settings -> Company Profile via
 * useCompanyBranding(). Falls back to the original "SE" mark when there
 * is no logo, or if the logo URL turns out to be broken (onError) —
 * never renders a broken-image icon.
 */
/**
 * Fold/collapse bug fix: when the sidebar is collapsed, each nav item's
 * hover tooltip used to be a plain absolutely-positioned child
 * (`left: calc(100% + 10px)` — see the old Sidebar.css), sitting inside
 * `.sidebar__nav`. That element has `overflow-y: auto` for the scrollable
 * item list, and per the CSS overflow spec, pairing `overflow-y: auto`
 * with `overflow-x: visible` forces the browser to compute overflow-x as
 * `auto` too (a box can't be scrollable on one axis and freely
 * overflowing on the other) — so every tooltip's box, even fully
 * transparent/unhovered ones, counted toward `.sidebar__nav`'s
 * *scrollable* content width, which is far wider than the ~76px
 * collapsed rail. That's the phantom horizontal scrollbar/"sidebar
 * shifts right" the user saw.
 *
 * Fix: render a single tooltip via a portal straight onto <body>,
 * positioned with `position: fixed` from the hovered link's own
 * getBoundingClientRect(). It never lives inside `.sidebar__nav`'s DOM
 * subtree, so it can no longer contribute to that element's scrollable
 * overflow — the collapsed rail can no longer be forced wider than its
 * own fixed width. See the matching `.sidebar__tooltip` rule in
 * Sidebar.css (now `position: fixed`, not `absolute`).
 */
function CollapsedTooltip({ tooltip }) {
  if (!tooltip) return null;
  return createPortal(
    <span className="sidebar__tooltip" style={{ top: tooltip.top, left: tooltip.left }}>
      {tooltip.label}
    </span>,
    document.body
  );
}

function CompanyBrandMark({ logoUrl }) {
  const [failed, setFailed] = useState(false);

  if (!logoUrl || failed) {
    return <span className="sidebar__brand-mark">SE</span>;
  }
  return (
    <span className="sidebar__brand-mark sidebar__brand-mark--logo">
      <img src={logoUrl} alt="Company logo" onError={() => setFailed(true)} />
    </span>
  );
}

export default function Sidebar({ isOpen, onNavigate, isCollapsed, onToggleCollapse }) {
  const { logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const { logo_url: logoUrl } = useCompanyBranding();

  // Fix (collapsed sidebar horizontal scrollbar) — see CollapsedTooltip
  // above. Only ever populated while isCollapsed, since expanded mode
  // shows full labels and never needs a tooltip.
  const [tooltip, setTooltip] = useState(null);

  function showTooltip(label) {
    return (event) => {
      if (!isCollapsed) return;
      const rect = event.currentTarget.getBoundingClientRect();
      setTooltip({ label, top: rect.top + rect.height / 2, left: rect.right + 10 });
    };
  }

  function hideTooltip() {
    setTooltip(null);
  }

  // Expanding the sidebar (or navigating away) should never leave a
  // stale portal-rendered tooltip floating on screen.
  useEffect(() => {
    if (!isCollapsed) setTooltip(null);
  }, [isCollapsed]);

  const visibleNavItems = NAV_ITEMS.filter(
    (item) => !item.requiredPermission || hasPermission(item.requiredPermission)
  );

  // Group the already-filtered items by their `group` tag, preserving
  // GROUP_ORDER and dropping any section that ends up empty (e.g. a role
  // with no permissions in "Management").
  const groupedNavItems = GROUP_ORDER.map((group) => ({
    group,
    items: visibleNavItems.filter((item) => item.group === group),
  })).filter((section) => section.items.length > 0);

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <nav
      className={`sidebar ${isOpen ? "sidebar--open" : ""} ${isCollapsed ? "sidebar--collapsed" : ""}`}
      aria-label="Main navigation"
    >
      <div className="sidebar__brand">
        <CompanyBrandMark logoUrl={logoUrl} />
        <div className="sidebar__brand-text">
          <p className="sidebar__brand-name">Shezad Enterprise</p>
          <p className="sidebar__brand-tagline">Iron &amp; Metal Recycling ERP</p>
        </div>
        <button
          type="button"
          className="sidebar__collapse-toggle"
          onClick={onToggleCollapse}
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          <span className={isCollapsed ? "sidebar__collapse-icon sidebar__collapse-icon--flipped" : "sidebar__collapse-icon"}>
            {icons.collapse}
          </span>
        </button>
      </div>

      <div className="sidebar__nav" role="navigation">
        {groupedNavItems.map((section) => (
          <div className="sidebar__group" key={section.group}>
            <p className="sidebar__group-label">{section.group}</p>
            <ul className="sidebar__group-list">
              {section.items.map((item) => (
                <li key={item.path}>
                  <NavLink
                    to={item.path}
                    onClick={onNavigate}
                    title={item.label}
                    onMouseEnter={showTooltip(item.label)}
                    onMouseLeave={hideTooltip}
                    onFocus={showTooltip(item.label)}
                    onBlur={hideTooltip}
                    className={({ isActive }) =>
                      `sidebar__nav-link${isActive ? " sidebar__nav-link--active" : ""}`
                    }
                  >
                    <span className="sidebar__nav-icon" aria-hidden="true">
                      {icons[item.icon]}
                    </span>
                    <span className="sidebar__nav-label">{item.label}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="sidebar__footer">
        <NavLink
          to="/security/sessions"
          onClick={onNavigate}
          title="Active Sessions"
          onMouseEnter={showTooltip("Active Sessions")}
          onMouseLeave={hideTooltip}
          onFocus={showTooltip("Active Sessions")}
          onBlur={hideTooltip}
          className={({ isActive }) =>
            `sidebar__nav-link${isActive ? " sidebar__nav-link--active" : ""}`
          }
        >
          <span className="sidebar__nav-icon" aria-hidden="true">
            {icons.security}
          </span>
          <span className="sidebar__nav-label">Active Sessions</span>
        </NavLink>
        <NavLink
          to="/security/login-history"
          onClick={onNavigate}
          title="Login History"
          onMouseEnter={showTooltip("Login History")}
          onMouseLeave={hideTooltip}
          onFocus={showTooltip("Login History")}
          onBlur={hideTooltip}
          className={({ isActive }) =>
            `sidebar__nav-link${isActive ? " sidebar__nav-link--active" : ""}`
          }
        >
          <span className="sidebar__nav-icon" aria-hidden="true">
            {icons.history}
          </span>
          <span className="sidebar__nav-label">Login History</span>
        </NavLink>
        <button
          type="button"
          className="sidebar__nav-link sidebar__logout"
          onClick={handleLogout}
          onMouseEnter={showTooltip("Logout")}
          onMouseLeave={hideTooltip}
          onFocus={showTooltip("Logout")}
          onBlur={hideTooltip}
        >
          <span className="sidebar__nav-icon" aria-hidden="true">
            {icons.logout}
          </span>
          <span className="sidebar__nav-label">Logout</span>
        </button>
      </div>
      <CollapsedTooltip tooltip={tooltip} />
    </nav>
  );
}
