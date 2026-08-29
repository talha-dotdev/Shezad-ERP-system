import { useEffect, useState } from "react";
import { getPublicBranding } from "../api/settingsService.js";

const FALLBACK = { name: "", logo_url: null };

// Module-level cache, same pattern as useDocumentFooterText/useOrganizationInfo
// — every consumer (Sidebar, LoginPage, AuthBrandPanel) shares one request
// instead of each firing its own on mount.
let cachedBranding = null;
let inFlightRequest = null;
const subscribers = new Set();

function notifySubscribers(branding) {
  subscribers.forEach((setState) => setState(branding));
}

/**
 * Logo fix (Issues 3 & 4 — Sidebar + Login page logo): reads the single
 * public company-branding endpoint (name + logo_url), sourced from the
 * same Organization row Settings -> Company Profile writes to. Falls
 * back to {name: "", logo_url: null} on any error so callers can always
 * render their own "SE" fallback mark rather than a broken image.
 *
 * Works whether the caller is authenticated or not (Login page renders
 * before a session exists) since the endpoint itself is unauthenticated.
 */
export default function useCompanyBranding() {
  const [branding, setBranding] = useState(cachedBranding || FALLBACK);

  useEffect(() => {
    subscribers.add(setBranding);
    if (cachedBranding) {
      setBranding(cachedBranding);
    } else {
      if (!inFlightRequest) {
        inFlightRequest = getPublicBranding().catch((error) => {
          // Logo fix debugging: this used to fail silently, making it
          // impossible to tell "no logo uploaded" apart from "the request
          // itself is broken" (wrong API URL, CORS, network down, backend
          // not restarted with the new route, etc). Check the browser
          // console (F12) if the Sidebar/Login logo isn't showing up.
          console.error("[useCompanyBranding] Failed to load company branding:", error);
          return FALLBACK;
        });
      }
      inFlightRequest.then((result) => {
        cachedBranding = result;
        notifySubscribers(result);
      });
    }
    return () => {
      subscribers.delete(setBranding);
    };
  }, []);

  return branding;
}

/**
 * Called after Settings -> Company Profile successfully uploads a new
 * logo (or saves the company name), so the Sidebar/Login/AuthBrandPanel
 * — all rendered from the module-level cache above — pick up the change
 * immediately in the same session instead of only after a refresh.
 */
export function refreshCompanyBranding() {
  inFlightRequest = getPublicBranding().catch((error) => {
    console.error("[useCompanyBranding] Failed to refresh company branding:", error);
    return FALLBACK;
  });
  inFlightRequest.then((result) => {
    cachedBranding = result;
    notifySubscribers(result);
  });
  return inFlightRequest;
}
