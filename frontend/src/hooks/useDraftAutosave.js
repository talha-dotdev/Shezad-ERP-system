import { useCallback, useEffect, useRef, useState } from "react";
import { createDraft, updateDraft, deleteDraft } from "../api/draftsService.js";

// Mirrors apps.drafts.models.SENSITIVE_KEY_SUBSTRINGS exactly — belt and
// suspenders alongside the backend's own stripping (see
// Draft.sanitize_data): a draft should never even leave the browser
// with an OTP/password/token/secret in it, but the backend strips it
// too in case a form's own code slips up.
const SENSITIVE_KEY_SUBSTRINGS = ["otp", "password", "token", "secret", "credential"];

function stripSensitiveKeys(value) {
  if (Array.isArray(value)) return value.map(stripSensitiveKeys);
  if (value && typeof value === "object") {
    const cleaned = {};
    for (const [key, val] of Object.entries(value)) {
      if (SENSITIVE_KEY_SUBSTRINGS.some((bad) => key.toLowerCase().includes(bad))) continue;
      cleaned[key] = stripSensitiveKeys(val);
    }
    return cleaned;
  }
  return value;
}

/**
 * Pre-handover fix (Problem 4 — "Automatic Draft System").
 *
 * Debounced autosave for any long/multi-field ERP form, backed by the
 * generic apps.drafts.models.Draft table via draftsService.js. A form
 * just does:
 *
 *   const draft = useDraftAutosave({
 *     module: "sales", formType: "new_sale",
 *     title: customerName || "Untitled sale",
 *     data: formState, isDirty: hasUnsavedChanges,
 *   });
 *   // on successful submit:
 *   await draft.discard();
 *   // to offer "Continue where you left off" (see DraftsPanel.jsx):
 *   draft.resumeFrom(pickedDraft); setFormState(pickedDraft.data);
 *
 * Save timing (doc: "500ms-1500ms after the user stops typing, do not
 * send a request on every keystroke"): a single debounce timer is
 * reset on every change to `data`/`title` while `isDirty` is true, and
 * only actually fires `debounceMs` (default 900ms) after changes stop.
 *
 * Draft id lifecycle: the FIRST successful save creates a new Draft row
 * and remembers its id (in a ref, not state — doesn't need to trigger a
 * re-render); every save after that PATCHes the same row, so a single
 * form session never creates more than one draft no matter how many
 * autosaves happen (matching the doc's "Support multiple drafts... Do
 * not overwrite every draft with one global object" — multiple
 * concurrent form sessions each get their own draft, but one session
 * doesn't spam duplicate rows for itself).
 *
 * Navigation protection (doc: "the draft should already be saved" and
 * explicitly NOT just a confirm() dialog): the returned cleanup
 * function flushes any still-pending debounced save immediately when
 * the calling component unmounts — which is exactly what happens when
 * React Router navigates away to another page inside the SPA (e.g. the
 * doc's "accidentally click Dashboard" scenario), so the in-flight
 * change is saved rather than lost to the timer never getting to fire.
 * (A hard browser-tab close bypasses React entirely and can't be
 * reliably intercepted with an authenticated request — that residual
 * risk window is bounded by debounceMs, i.e. at most ~1s of typing,
 * which is what the "500ms-1500ms" debounce window is for in the first
 * place.)
 *
 * Never call this with form state that might contain an OTP, password,
 * or token field — but even if one sneaks in, stripSensitiveKeys()
 * removes it here before the request is even sent (and the backend
 * strips it again independently, so this is defense in depth, not the
 * only protection).
 */
export default function useDraftAutosave({
  module,
  formType,
  recordId = "",
  title,
  data,
  isDirty,
  enabled = true,
  debounceMs = 900,
}) {
  const draftIdRef = useRef(null);
  const timerRef = useRef(null);
  const latestRef = useRef({ title, data });
  const [status, setStatus] = useState("idle"); // idle | saving | saved | error
  const [lastSavedAt, setLastSavedAt] = useState(null);

  latestRef.current = { title, data };

  const save = useCallback(async () => {
    const { title: currentTitle, data: currentData } = latestRef.current;
    const cleanData = stripSensitiveKeys(currentData);
    setStatus("saving");
    try {
      if (draftIdRef.current) {
        await updateDraft(draftIdRef.current, { title: currentTitle, data: cleanData });
      } else {
        const created = await createDraft({
          module,
          form_type: formType,
          record_id: recordId,
          title: currentTitle || "Untitled",
          data: cleanData,
        });
        draftIdRef.current = created.id;
      }
      setStatus("saved");
      setLastSavedAt(new Date());
    } catch {
      // Best-effort — a failed autosave just means the debounce timer
      // will try again on the next change. Never surfaces as a blocking
      // error to the person mid-typing.
      setStatus("error");
    }
  }, [module, formType, recordId]);

  useEffect(() => {
    if (!enabled || !isDirty) return undefined;
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(save, debounceMs);
    return () => clearTimeout(timerRef.current);
    // Re-run whenever the form's own data actually changes — `data` is
    // typically a plain object literal recreated every render, so it's
    // compared by JSON content rather than reference.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, isDirty, JSON.stringify(data), title, debounceMs, save]);

  // Navigation protection — flush a still-pending save on unmount (see
  // docstring above). Only fires if a debounce timer was actually
  // pending, so mounting/unmounting a clean, untouched form never
  // creates an empty draft.
  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
        save();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const saveNow = useCallback(() => {
    clearTimeout(timerRef.current);
    return save();
  }, [save]);

  /** Call once the real record (Sale/Purchase/...) is successfully
   * created — deletes the draft (doc: "the draft must be removed").
   * Never call this on a failed submission — the doc is explicit that a
   * failed API call must NOT lose the person's draft. */
  const discard = useCallback(async () => {
    clearTimeout(timerRef.current);
    const id = draftIdRef.current;
    draftIdRef.current = null;
    if (id) {
      try {
        await deleteDraft(id);
      } catch {
        // Already best-effort from the person's point of view — the
        // record they actually care about (the Sale/Purchase/...) was
        // already created successfully by this point.
      }
    }
  }, []);

  /** Call when the person picks "Continue" on an existing draft
   * (DraftsPanel.jsx) — binds all FUTURE autosaves to that draft's id
   * instead of creating a brand new one. The caller is responsible for
   * actually restoring `draft.data` into its own form state. */
  const resumeFrom = useCallback((draft) => {
    draftIdRef.current = draft.id;
  }, []);

  return { status, lastSavedAt, saveNow, discard, resumeFrom };
}
