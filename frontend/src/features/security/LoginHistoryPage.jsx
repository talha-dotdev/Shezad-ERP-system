import { useCallback, useEffect, useState } from "react";
import * as loginHistoryService from "../../api/loginHistoryService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./LoginHistoryPage.css";

function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return value;
  }
}

const FILTERS = [
  { value: "all", label: "All attempts" },
  { value: "true", label: "Successful only" },
  { value: "false", label: "Failed only" },
];

/**
 * Phase 8 — Settings > Login History. Shows every login attempt against
 * this account (successful and failed alike — see backend LoginHistory
 * model docstring for why failures are recorded too), most recent first,
 * with a filter for successful-vs-failed and simple prev/next pagination
 * matching apps.core.pagination.StandardResultsPagination's envelope.
 *
 * Only ever shows the signed-in person's own history — viewing someone
 * else's (via ?user_id=) is a backend capability for Owner/Manager
 * tooling, not exposed as a picker here; that's better suited to a
 * future per-user admin screen (Phase 11/12) than bolted onto this page.
 */
export default function LoginHistoryPage() {
  const [entries, setEntries] = useState([]);
  const [page, setPage] = useState(1);
  const [pageInfo, setPageInfo] = useState({ next: null, previous: null, count: 0 });
  const [filter, setFilter] = useState("all");
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  const loadHistory = useCallback(async (targetPage, targetFilter) => {
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = await loginHistoryService.listLoginHistory({
        page: targetPage,
        successful: targetFilter === "all" ? undefined : targetFilter,
      });
      setEntries(data.results || []);
      setPageInfo({ next: data.next, previous: data.previous, count: data.count });
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't load your login history."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory(page, filter);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, filter]);

  function handleFilterChange(value) {
    setFilter(value);
    setPage(1);
  }

  return (
    <div className="tfa-page">
      <h1 className="tfa-page__title">Login History</h1>
      <p className="tfa-page__subtitle">
        Every sign-in attempt on your account, successful or not. If you see an
        attempt you don&apos;t recognize, change your password right away.
      </p>

      {errorMessage && (
        <p className="tfa-page__error" role="alert">
          {errorMessage}
        </p>
      )}

      <section className="tfa-card">
        <div className="login-history__header">
          <h2 className="tfa-card__title">
            Attempts{pageInfo.count ? ` (${pageInfo.count})` : ""}
          </h2>
          <div className="login-history__filters">
            {FILTERS.map((option) => (
              <button
                key={option.value}
                type="button"
                className={`login-history__filter${
                  filter === option.value ? " login-history__filter--active" : ""
                }`}
                onClick={() => handleFilterChange(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        {isLoading ? (
          <p className="tfa-card__meta">Loading…</p>
        ) : entries.length === 0 ? (
          <p className="tfa-card__meta">No login attempts found.</p>
        ) : (
          <ul className="login-history__list">
            {entries.map((entry) => (
              <li key={entry.id} className="login-history__item">
                <span
                  className={`login-history__status ${
                    entry.was_successful
                      ? "login-history__status--success"
                      : "login-history__status--failed"
                  }`}
                >
                  {entry.was_successful ? "Success" : "Failed"}
                </span>
                <div className="login-history__item-main">
                  <span className="login-history__device">
                    {entry.browser || "Unknown browser"} on {entry.device || "Unknown device"}
                    {entry.used_two_factor && (
                      <span className="login-history__badge">2FA</span>
                    )}
                  </span>
                  <span className="login-history__meta">
                    {entry.ip_address || "Unknown IP"} · {formatDateTime(entry.login_at)}
                    {entry.logout_at && ` · Logged out ${formatDateTime(entry.logout_at)}`}
                  </span>
                  {!entry.was_successful && entry.failure_reason_display && (
                    <span className="login-history__reason">{entry.failure_reason_display}</span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}

        {(pageInfo.next || pageInfo.previous) && (
          <div className="login-history__pagination">
            <button
              type="button"
              className="tfa-button tfa-button--ghost"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={!pageInfo.previous || isLoading}
            >
              Previous
            </button>
            <button
              type="button"
              className="tfa-button tfa-button--ghost"
              onClick={() => setPage((p) => p + 1)}
              disabled={!pageInfo.next || isLoading}
            >
              Next
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
