import { Link } from "react-router-dom";
import { formatCurrency, formatDate } from "../../../utils/formatCurrency.js";
import "./RecentTransactionsTable.css";

const STATUS_CLASS = {
  Paid: "status-badge--paid",
  Credit: "status-badge--credit",
  Partial: "status-badge--partial",
};

/**
 * Integration phase: rows come from apps.khata's centralized
 * transactions feed (KhataTransactionsView, via useDashboardData) — the
 * same merged Sales/Purchase payments, returns, adjustments, and loan
 * activity the /khata/transactions page itself lists, just the latest
 * few for the Dashboard.
 */
export default function RecentTransactionsTable({ recentTransactions = [] }) {
  return (
    <section className="recent-transactions" aria-label="Recent transactions">
      <div className="recent-transactions__toolbar">
        <h2 className="dashboard-section__title recent-transactions__title">Recent Transactions</h2>

        {/* Frontend-only placeholder — filters/search will wire to the
            backend once transaction listing exists. */}
        <div className="recent-transactions__search">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <circle cx="8.7" cy="8.7" r="5.7" />
            <path d="M17 17l-3.9-3.9" strokeLinecap="round" />
          </svg>
          <input type="text" placeholder="Search transactions..." disabled />
        </div>

        <Link to="/khata/transactions" className="dashboard-section__link">View all</Link>
      </div>

      {recentTransactions.length === 0 ? (
        <div className="empty-state">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <path d="M4 3.2h9.4a1.6 1.6 0 0 1 1.6 1.6v11.4H5.6A1.6 1.6 0 0 1 4 14.6z" />
            <path d="M4 3.2A1.6 1.6 0 0 0 4 16.2" />
            <path d="M7 7h6M7 10h6" strokeLinecap="round" />
          </svg>
          <p className="empty-state__title">No transactions yet</p>
          <p className="empty-state__detail">Purchases, sales, and payments will show up here once recorded.</p>
        </div>
      ) : (
        <>
          <div className="recent-transactions__table-wrap">
            <table className="recent-transactions__table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Type</th>
                  <th>Party</th>
                  <th>Date</th>
                  <th className="recent-transactions__col-amount">Amount</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentTransactions.map((txn, index) => (
                  // Key is the composite source/source_id pair computed in
                  // useDashboardData's mapTransaction — genuinely unique
                  // per underlying database row, unlike `txn.id` (the
                  // human-readable reference shown in the ID column
                  // below, which two different rows can share — see
                  // mapTransaction's comment for why). Index is only a
                  // last-resort fallback for the unexpected case of a row
                  // missing both `source` and `source_id`.
                  <tr key={txn.key ?? `txn-fallback-${index}`}>
                    <td className="recent-transactions__id">{txn.id}</td>
                    <td>{txn.type}</td>
                    <td>{txn.party}</td>
                    <td>{formatDate(txn.date)}</td>
                    <td className="recent-transactions__col-amount">{formatCurrency(txn.amount)}</td>
                    <td>
                      <span className={`status-badge ${STATUS_CLASS[txn.status] || ""}`}>{txn.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Placeholder pager — pagination logic ships with real list data. */}
          <div className="recent-transactions__pagination">
            <span className="recent-transactions__pagination-info">
              Showing {recentTransactions.length} of {recentTransactions.length}
            </span>
            <div className="recent-transactions__pagination-controls">
              <button type="button" disabled aria-label="Previous page">
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                  <path d="M12 4.5 6.5 10l5.5 5.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <span className="recent-transactions__pagination-page">1</span>
              <button type="button" disabled aria-label="Next page">
                <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                  <path d="M8 4.5 13.5 10 8 15.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
