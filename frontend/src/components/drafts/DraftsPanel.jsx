import { useEffect, useState } from "react";
import { listDrafts, deleteDraft } from "../../api/draftsService.js";
import "./DraftsPanel.css";

/** "2 minutes ago" / "Today 2:30 PM" style relative time, matching the
 * doc's own mockups ("Last saved: 2 minutes ago", "Last saved: Today
 * 2:30 PM"). Deliberately simple — no date library dependency for
 * something this small. */
function formatSavedAt(isoString) {
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now - date;
  const diffMinutes = Math.floor(diffMs / 60000);

  if (diffMinutes < 1) return "just now";
  if (diffMinutes < 60) return `${diffMinutes} minute${diffMinutes === 1 ? "" : "s"} ago`;

  const isToday = date.toDateString() === now.toDateString();
  const time = date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  if (isToday) return `Today ${time}`;
  return `${date.toLocaleDateString()} ${time}`;
}

/**
 * Pre-handover fix (Problem 4 — "Automatic Draft System", "DRAFT
 * LIST"). A reusable "Drafts (N)" panel — every module's list/create
 * page renders one of these above its form/table, pointed at that
 * module's own `module`/`formType` pair. Fetches this user's drafts for
 * that form (apps.drafts.views.DraftViewSet already scopes to the
 * requesting user — see its docstring), and offers Continue (restore
 * that draft into the form) / Delete (discard it) per row, matching the
 * doc's own "1. Sale — ABC Company ... [Continue] [Delete]" mockup.
 *
 * Renders nothing at all (not even an empty "Drafts (0)" header) when
 * there are no drafts, so pages that never had any drafts look
 * unchanged.
 */
export default function DraftsPanel({ module, formType, recordId = "", onContinue }) {
  const [drafts, setDrafts] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    const params = { module, form_type: formType };
    if (recordId) params.record_id = recordId;
    listDrafts(params)
      .then((result) => {
        if (!cancelled) setDrafts(result.results || result || []);
      })
      .catch(() => {
        if (!cancelled) setDrafts([]);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [module, formType, recordId]);

  async function handleDelete(id) {
    setDrafts((current) => current.filter((draft) => draft.id !== id));
    try {
      await deleteDraft(id);
    } catch {
      // Best-effort — if this fails, the draft simply reappears next
      // time the panel refetches, which is a harmless outcome (not a
      // silent data-loss risk in either direction).
    }
  }

  if (isLoading || drafts.length === 0) return null;

  return (
    <div className="drafts-panel">
      <h3 className="drafts-panel__title">Drafts ({drafts.length})</h3>
      <ul className="drafts-panel__list">
        {drafts.map((draft) => (
          <li key={draft.id} className="drafts-panel__item">
            <div>
              <p className="drafts-panel__item-title">{draft.title || "Untitled"}</p>
              <p className="drafts-panel__item-meta">Last saved: {formatSavedAt(draft.updated_at)}</p>
            </div>
            <div className="drafts-panel__item-actions">
              <button
                type="button"
                className="drafts-panel__continue"
                onClick={() => onContinue(draft)}
              >
                Continue
              </button>
              <button
                type="button"
                className="drafts-panel__delete"
                onClick={() => handleDelete(draft.id)}
              >
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
