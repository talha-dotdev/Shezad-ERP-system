import DashboardHeader from "./components/DashboardHeader.jsx";
import KpiCardsGrid from "./components/KpiCardsGrid.jsx";
import QuickActions from "./components/QuickActions.jsx";
import ChartsSection from "./components/ChartsSection.jsx";
import InventorySummary from "./components/InventorySummary.jsx";
import RecentTransactionsTable from "./components/RecentTransactionsTable.jsx";
import RecentActivityPanel from "./components/RecentActivityPanel.jsx";
import AlertsPanel from "./components/AlertsPanel.jsx";
import { useDashboardData } from "./useDashboardData.js";
import "./DashboardPage.css";

/**
 * Integration phase: the Dashboard now reads real data through
 * useDashboardData (Sales/Purchases/Khata/Inventory dashboards, the
 * Sales/Purchase Report registers, and the Audit Log) instead of the
 * earlier Phase-2 mock module — every section here is a real,
 * permission-gated window onto the same modules their own dedicated
 * pages already show, so a number can never disagree between the
 * Dashboard and, say, the Sales Dashboard or Khata page.
 *
 * Still purely a composition layer: each section component owns its
 * own rendering; this page only owns the single data fetch (via the
 * hook) and the loading/error states around it.
 */
export default function DashboardPage() {
  const {
    isLoading,
    error,
    kpis,
    charts,
    inventorySummary,
    recentTransactions,
    recentActivity,
    alerts,
    refresh,
  } = useDashboardData();

  return (
    <div className="dashboard-page">
      <DashboardHeader onRefresh={refresh} isRefreshing={isLoading} />

      {error && (
        <div className="dashboard-page__error" role="alert">
          <p>{error}</p>
          <button type="button" onClick={refresh}>Retry</button>
        </div>
      )}

      {isLoading ? (
        <div className="dashboard-page__loading">
          <div className="kpi-cards-grid">
            {Array.from({ length: 4 }).map((_, i) => (
              <div className="dashboard-page__skeleton-tile" key={i} />
            ))}
          </div>
        </div>
      ) : (
        <>
          <KpiCardsGrid kpis={kpis} />
          <QuickActions />
          <ChartsSection charts={charts} />
          <InventorySummary inventorySummary={inventorySummary} />
          <RecentTransactionsTable recentTransactions={recentTransactions} />

          <div className="dashboard-page__bottom-grid">
            <RecentActivityPanel recentActivity={recentActivity} />
            <AlertsPanel alerts={alerts} />
          </div>
        </>
      )}
    </div>
  );
}
