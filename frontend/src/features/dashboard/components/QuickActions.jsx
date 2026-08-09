import { quickActions } from "../data/dashboardMockData.js";
import { quickActionIcons } from "./quickActionIcons.jsx";
import "./QuickActions.css";

/**
 * Phase 2 scope: these are visual placeholders only. Each will eventually
 * open its corresponding form/page (New Purchase, New Sale, etc.), but
 * those modules and routes don't exist yet — wiring navigation here now
 * would point at pages that 404. Intentionally no onClick/navigation.
 */
export default function QuickActions() {
  return (
    <section className="quick-actions" aria-label="Quick actions">
      <h2 className="dashboard-section__title">Quick Actions</h2>
      <div className="quick-actions__grid">
        {quickActions.map((action) => (
          <button key={action.id} type="button" className="quick-actions__item">
            <span className="quick-actions__icon" aria-hidden="true">
              {quickActionIcons[action.icon]}
            </span>
            <span className="quick-actions__label">{action.label}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
