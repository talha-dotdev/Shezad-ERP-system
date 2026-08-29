import { useState } from "react";
import useCompanyBranding from "../../hooks/useCompanyBranding.js";
import "./AuthBrandPanel.css";

/**
 * Left-hand branding panel shared by every auth screen (login, forgot
 * password, reset password, 2FA). Pure presentation — no auth logic — so
 * it drops into any auth page's markup without touching that page's form
 * behavior. Hidden below the tablet breakpoint (see CSS), where auth
 * pages fall back to the single-column card they already had.
 *
 * Logo fix: shows the uploaded company logo (same source as Sidebar/
 * Login/Reports) instead of the "SE" mark when one exists.
 */
export default function AuthBrandPanel() {
  const { logo_url: logoUrl } = useCompanyBranding();
  const [logoFailed, setLogoFailed] = useState(false);

  return (
    <div className="auth-brand" aria-hidden="true">
      <div className="auth-brand__grid" />
      <div className="auth-brand__glow" />

      <div className="auth-brand__content">
        <div className="auth-brand__logo">
          {logoUrl && !logoFailed ? (
            <span className="auth-brand__logo-mark auth-brand__logo-mark--image">
              <img src={logoUrl} alt="" onError={() => setLogoFailed(true)} />
            </span>
          ) : (
            <span className="auth-brand__logo-mark">SE</span>
          )}
          <div>
            <p className="auth-brand__logo-name">Shezad Enterprise</p>
            <p className="auth-brand__logo-tagline">Iron &amp; Metal Recycling ERP</p>
          </div>
        </div>

        <div className="auth-brand__headline">
          <h2>Run your whole scrap trading operation from one place.</h2>
          <p>Sales, purchases, inventory, khata and reports — one system, one source of truth.</p>
        </div>

        {/* Abstract dashboard-inspired graphic — a quiet nod to the
            product itself rather than a literal screenshot, so it never
            goes stale as the real UI evolves. */}
        <div className="auth-brand__mock">
          <div className="auth-brand__mock-bar auth-brand__mock-bar--top">
            <span />
            <span />
            <span />
          </div>
          <div className="auth-brand__mock-kpis">
            <div className="auth-brand__mock-kpi">
              <span className="auth-brand__mock-kpi-label">Sales</span>
              <span className="auth-brand__mock-kpi-bar" style={{ "--w": "78%" }} />
            </div>
            <div className="auth-brand__mock-kpi">
              <span className="auth-brand__mock-kpi-label">Inventory</span>
              <span className="auth-brand__mock-kpi-bar" style={{ "--w": "54%" }} />
            </div>
            <div className="auth-brand__mock-kpi">
              <span className="auth-brand__mock-kpi-label">Receivables</span>
              <span className="auth-brand__mock-kpi-bar" style={{ "--w": "36%" }} />
            </div>
          </div>
          <svg className="auth-brand__mock-chart" viewBox="0 0 260 70" preserveAspectRatio="none">
            <polyline
              points="0,52 32,44 64,48 96,30 128,36 160,18 192,24 224,10 260,16"
              fill="none"
              stroke="var(--accent)"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>

        <ul className="auth-brand__features">
          <li>Real-time sales, purchases &amp; inventory visibility</li>
          <li>Customer &amp; supplier khata, always reconciled</li>
          <li>Reports and statements, one click away</li>
        </ul>
      </div>

      <p className="auth-brand__footer">Built for iron &amp; metal recycling trading businesses.</p>
    </div>
  );
}
