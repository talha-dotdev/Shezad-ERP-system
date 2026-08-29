import { useEffect, useState } from "react";
import { listSettings } from "../api/settingsService.js";

const DEFAULT_FOOTER_TEXT = "Made by Talha";

// Module-level cache: the footer text is the same for every receipt/
// statement rendered in a session and rarely changes, so this avoids
// re-fetching settings-summary on every dialog/page mount.
let cachedFooterText = null;
let inFlightRequest = null;

/**
 * Settings module (Phase 2) — resolves "documents.footer_text" (Settings
 * -> Printing & Documents, apps.core.settings_registry) so
 * ReceiptDialog.jsx, PaymentReceiptPage.jsx, and ReportPrintChrome.jsx
 * all read the same source instead of each hardcoding its own
 * "Made by Talha" string (see the Settings module inspection report,
 * Section 9/18). Falls back to that exact default on any error (no
 * override set yet, network hiccup, insufficient permission) so a
 * printed receipt or report never renders with a blank footer.
 */
export default function useDocumentFooterText() {
  const [footerText, setFooterText] = useState(cachedFooterText || DEFAULT_FOOTER_TEXT);

  useEffect(() => {
    if (cachedFooterText) {
      setFooterText(cachedFooterText);
      return;
    }
    if (!inFlightRequest) {
      inFlightRequest = listSettings()
        .then((items) => {
          const setting = items.find((item) => item.key === "documents.footer_text");
          cachedFooterText = setting?.value || DEFAULT_FOOTER_TEXT;
          return cachedFooterText;
        })
        .catch(() => DEFAULT_FOOTER_TEXT);
    }
    let cancelled = false;
    inFlightRequest.then((text) => {
      if (!cancelled) setFooterText(text);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  return footerText;
}
