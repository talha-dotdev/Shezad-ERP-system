import { recentActivity } from "../data/dashboardMockData.js";
import "./RecentActivityPanel.css";

export default function RecentActivityPanel() {
  return (
    <section className="recent-activity" aria-label="Recent activity">
      <h2 className="dashboard-section__title">Recent Activity</h2>
      {recentActivity.length === 0 ? (
        <div className="empty-state">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <circle cx="10" cy="10" r="7.2" />
            <path d="M10 6v4l2.6 1.6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <p className="empty-state__title">No recent activity</p>
          <p className="empty-state__detail">Staff actions will appear here as they happen.</p>
        </div>
      ) : (
        <ul className="recent-activity__list">
          {recentActivity.map((item) => (
            <li key={item.id} className="recent-activity__item">
              <span className="recent-activity__dot" aria-hidden="true" />
              <div className="recent-activity__body">
                <p className="recent-activity__text">
                  <span className="recent-activity__actor">{item.actor}</span> {item.action}
                </p>
                <p className="recent-activity__time">{item.timestamp}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
