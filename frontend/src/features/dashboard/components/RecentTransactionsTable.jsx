import { formatCurrency, formatDate } from "../../../utils/formatCurrency.js";
import { recentTransactions } from "../data/dashboardMockData.js";
import "./RecentTransactionsTable.css";

const STATUS_CLASS = {
  Paid: "status-badge--paid",
  Credit: "status-badge--credit",
  Partial: "status-badge--partial",
};

export default function RecentTransactionsTable() {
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
                {recentTransactions.map((txn) => (
                  <tr key={txn.id}>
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
