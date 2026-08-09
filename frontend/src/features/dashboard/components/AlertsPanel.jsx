import { alerts } from "../data/dashboardMockData.js";
import "./AlertsPanel.css";

export default function AlertsPanel() {
  return (
    <section className="alerts-panel" aria-label="Alerts">
      <h2 className="dashboard-section__title">Alerts</h2>
      {alerts.length === 0 ? (
        <div className="empty-state">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <path d="M10 3.5 17.5 16h-15z" strokeLinejoin="round" />
            <path d="M10 8.2v3.2" strokeLinecap="round" />
            <circle cx="10" cy="13.6" r="0.15" fill="currentColor" stroke="none" />
          </svg>
          <p className="empty-state__title">No alerts</p>
          <p className="empty-state__detail">Low stock, payment due, and balance alerts will show up here.</p>
        </div>
      ) : (
        <ul className="alerts-panel__list">
          {alerts.map((alert) => (
            <li key={alert.id} className={`alerts-panel__item alerts-panel__item--${alert.severity}`}>
              <p className="alerts-panel__type">{alert.type}</p>
              <p className="alerts-panel__message">{alert.message}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
