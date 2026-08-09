import DashboardHeader from "./components/DashboardHeader.jsx";
import KpiCardsGrid from "./components/KpiCardsGrid.jsx";
import QuickActions from "./components/QuickActions.jsx";
import ChartsSection from "./components/ChartsSection.jsx";
import InventorySummary from "./components/InventorySummary.jsx";
import RecentTransactionsTable from "./components/RecentTransactionsTable.jsx";
import RecentActivityPanel from "./components/RecentActivityPanel.jsx";
import AlertsPanel from "./components/AlertsPanel.jsx";
import "./DashboardPage.css";

/**
 * Phase 2: the real Dashboard UI, replacing the Phase 1 placeholder.
 *
 * Purely presentational composition — every section is its own component
 * under features/dashboard/components, all reading from the single mock
 * data module (features/dashboard/data/dashboardMockData.js). No API
 * calls, no business logic, no routing changes: swapping mock data for
 * live data later is a change to that one data module and, eventually,
 * a data-fetching hook — not a rewrite of this page or its children.
 */
export default function DashboardPage() {
  return (
    <div className="dashboard-page">
      <DashboardHeader />
      <KpiCardsGrid />
      <QuickActions />
      <ChartsSection />
      <InventorySummary />
      <RecentTransactionsTable />

      <div className="dashboard-page__bottom-grid">
        <RecentActivityPanel />
        <AlertsPanel />
      </div>
    </div>
  );
}
