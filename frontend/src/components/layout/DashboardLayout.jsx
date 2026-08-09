import { useState } from "react";
import Sidebar from "./Sidebar.jsx";
import "./DashboardLayout.css";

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

  function closeMobileNav() {
    setIsMobileNavOpen(false);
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

        <main className="dashboard-shell__content">{children}</main>
      </div>
    </div>
  );
}
