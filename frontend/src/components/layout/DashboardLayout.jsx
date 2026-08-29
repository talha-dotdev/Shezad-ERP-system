import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar.jsx";
import SearchBox from "../common/SearchBox.jsx";
import NotificationBell from "../common/NotificationBell.jsx";
import ThemeToggle from "../common/ThemeToggle.jsx";
import UserMenu from "../common/UserMenu.jsx";
import GlobalSearchResults from "./GlobalSearchResults.jsx";
import { useGlobalSearch } from "./useGlobalSearch.js";
import "./DashboardLayout.css";

/**
 * Maps the first path segment to a human page title for the desktop
 * header's breadcrumb. Purely presentational — does not affect routing.
 * Falls back to a capitalized version of the segment for any path not
 * listed here, so a future module never renders a blank breadcrumb.
 */
const PAGE_TITLES = {
  dashboard: "Dashboard",
  customers: "Customers",
  suppliers: "Suppliers",
  inventory: "Inventory",
  employees: "Employees",
  purchases: "Purchases",
  sales: "Sales",
  khata: "Khata",
  reports: "Reports",
  settings: "Settings",
  security: "Security",
};

function usePageTitle() {
  const { pathname } = useLocation();
  const segment = pathname.split("/").filter(Boolean)[0] || "dashboard";
  return PAGE_TITLES[segment] || segment.charAt(0).toUpperCase() + segment.slice(1);
}

/**
 * Reusable page shell for every authenticated screen: sidebar on the left,
 * page content on the right. Nothing about this component is specific to
 * the Dashboard page itself — every future module (Customers, Purchases,
 * Sales...) wraps its page content in this same layout, so the sidebar,
 * responsive drawer behavior, and mobile topbar are built exactly once.
 *
 * Usage: <DashboardLayout><SomePage /></DashboardLayout>
 *
 * UI-only addition: desktop sidebar can be collapsed to an icon rail via
 * local state here. This does not touch routing, auth, or any existing
 * state management — it only controls layout width/classes.
 */
export default function DashboardLayout({ children }) {
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false);
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const pageTitle = usePageTitle();
  const navigate = useNavigate();
  const { query, setQuery, results, isLoading, hasQuery } = useGlobalSearch();

  function closeMobileNav() {
    setIsMobileNavOpen(false);
  }

  function handleResultSelect() {
    setQuery("");
    setIsSearchFocused(false);
  }

  function handleSearchKeyDown(event) {
    if (event.key === "Enter" && results && results.length > 0) {
      const first = results[0].items[0];
      if (first) {
        navigate(first.to);
        handleResultSelect();
      }
    }
    if (event.key === "Escape") {
      setIsSearchFocused(false);
      event.currentTarget.blur();
    }
  }

  return (
    <div className={`dashboard-shell ${isCollapsed ? "dashboard-shell--collapsed" : ""}`}>
      <Sidebar
        isOpen={isMobileNavOpen}
        onNavigate={closeMobileNav}
        isCollapsed={isCollapsed}
        onToggleCollapse={() => setIsCollapsed((c) => !c)}
      />

      {isMobileNavOpen && (
        <button
          type="button"
          className="dashboard-shell__backdrop"
          aria-label="Close navigation"
          onClick={closeMobileNav}
        />
      )}

      <div className="dashboard-shell__main">
        <header className="dashboard-topbar">
          <button
            type="button"
            className="dashboard-topbar__toggle"
            aria-label={isMobileNavOpen ? "Close navigation" : "Open navigation"}
            aria-expanded={isMobileNavOpen}
            onClick={() => setIsMobileNavOpen((open) => !open)}
          >
            <span />
            <span />
            <span />
          </button>
          <span className="dashboard-topbar__title">Shezad Enterprise</span>
        </header>

        {/* Persistent desktop header — shared across every authenticated
            page since DashboardLayout wraps them all. Breadcrumb + search
            + notifications + theme toggle + account menu, composed from
            existing components only (no new data/logic introduced). */}
        <header className="app-header">
          <div className="app-header__breadcrumb">
            <span className="app-header__crumb app-header__crumb--root">Shezad Enterprise</span>
            <span className="app-header__crumb-sep" aria-hidden="true">
              &rsaquo;
            </span>
            <span className="app-header__crumb app-header__crumb--current">{pageTitle}</span>
          </div>

          <div className="app-header__search">
            <SearchBox
              placeholder="Search products, orders, customers..."
              value={query}
              onChange={setQuery}
              onKeyDown={handleSearchKeyDown}
              onFocus={() => setIsSearchFocused(true)}
              onBlur={() => setTimeout(() => setIsSearchFocused(false), 150)}
              dropdown={
                isSearchFocused && (
                  <GlobalSearchResults
                    isLoading={isLoading}
                    hasQuery={hasQuery}
                    sections={results}
                    onSelect={handleResultSelect}
                  />
                )
              }
            />
          </div>

          <div className="app-header__actions">
            <NotificationBell items={[]} />
            <ThemeToggle />
            <span className="app-header__divider" aria-hidden="true" />
            <UserMenu />
          </div>
        </header>

        <main className="dashboard-shell__content">{children}</main>
      </div>
    </div>
  );
}
