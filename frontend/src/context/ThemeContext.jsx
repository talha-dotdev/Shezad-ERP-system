import { createContext, useContext, useEffect, useMemo, useState } from "react";

/**
 * Global appearance system — UI concern only. Completely separate from
 * AuthContext: no auth state, tokens, or user data lives here, and
 * nothing here calls the API. Mirrors the inline snippet in index.html so
 * the very first render already has the right value (no flash).
 *
 * Three independent preferences, each with its own localStorage key and
 * its own <html> attribute so index.css can target them:
 *   - theme ("light" | "dark"): the actual applied color scheme.
 *     Preference order: explicit choice > OS `prefers-color-scheme` >
 *     "light". `mode` additionally tracks whether the person picked
 *     "system" so Settings can show that as its own radio option
 *     instead of collapsing it into whatever it currently resolves to.
 *   - accent ("emerald" | "sky" | "amber" | "violet"): a small, fixed
 *     set of safe presets (see index.css) — never arbitrary user CSS,
 *     per the brief. Defaults to "emerald" (the product's brand accent).
 *   - density ("comfortable" | "compact"): tightens a handful of
 *     high-traffic paddings (page content, table cells, KPI cards) via
 *     `html[data-density="compact"]` rules alongside each component's
 *     existing CSS, rather than a global spacing-scale rewrite.
 *
 * ThemeToggle's existing `theme`/`toggleTheme` API is untouched — this
 * is purely additive so nothing that already reads this context breaks.
 */
const STORAGE_KEY = "shezad-erp-theme";
const MODE_STORAGE_KEY = "shezad-erp-theme-mode";
const ACCENT_STORAGE_KEY = "shezad-erp-accent";
const DENSITY_STORAGE_KEY = "shezad-erp-density";

export const ACCENT_OPTIONS = [
  { value: "emerald", label: "Emerald", swatch: "#10b981" },
  { value: "sky", label: "Sky Blue", swatch: "#3b82f6" },
  { value: "amber", label: "Amber", swatch: "#f59e0b" },
  { value: "violet", label: "Violet", swatch: "#7c6fe0" },
];

const ThemeContext = createContext(null);

function getSystemTheme() {
  if (typeof window === "undefined" || !window.matchMedia) return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function getStoredTheme() {
  if (typeof window === "undefined") return null;
  const stored = window.localStorage.getItem(STORAGE_KEY);
  return stored === "light" || stored === "dark" ? stored : null;
}

function getStoredMode() {
  if (typeof window === "undefined") return null;
  const stored = window.localStorage.getItem(MODE_STORAGE_KEY);
  return stored === "light" || stored === "dark" || stored === "system" ? stored : null;
}

function getStoredAccent() {
  if (typeof window === "undefined") return "emerald";
  const stored = window.localStorage.getItem(ACCENT_STORAGE_KEY);
  return ACCENT_OPTIONS.some((o) => o.value === stored) ? stored : "emerald";
}

function getStoredDensity() {
  if (typeof window === "undefined") return "comfortable";
  const stored = window.localStorage.getItem(DENSITY_STORAGE_KEY);
  return stored === "compact" ? "compact" : "comfortable";
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => getStoredTheme() || getSystemTheme());
  const [hasExplicitPreference, setHasExplicitPreference] = useState(() => getStoredTheme() !== null);
  const [mode, setModeState] = useState(() => getStoredMode() || (getStoredTheme() ? getStoredTheme() : "system"));
  const [accent, setAccentState] = useState(getStoredAccent);
  const [density, setDensityState] = useState(getStoredDensity);

  // Reflect the current theme/accent/density on <html> so every CSS
  // variable defined in index.css (and every component that consumes
  // them) updates at once.
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.setAttribute("data-accent", accent);
    window.localStorage.setItem(ACCENT_STORAGE_KEY, accent);
  }, [accent]);

  useEffect(() => {
    document.documentElement.setAttribute("data-density", density);
    window.localStorage.setItem(DENSITY_STORAGE_KEY, density);
  }, [density]);

  // Follow the OS theme live, but only while the user hasn't made an
  // explicit choice of their own (mode === "system").
  useEffect(() => {
    if (hasExplicitPreference || !window.matchMedia) return undefined;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    function handleChange(event) {
      setThemeState(event.matches ? "dark" : "light");
    }
    media.addEventListener("change", handleChange);
    return () => media.removeEventListener("change", handleChange);
  }, [hasExplicitPreference]);

  function setTheme(nextTheme) {
    setThemeState(nextTheme);
    setModeState(nextTheme);
    setHasExplicitPreference(true);
    window.localStorage.setItem(STORAGE_KEY, nextTheme);
    window.localStorage.setItem(MODE_STORAGE_KEY, nextTheme);
  }

  function toggleTheme() {
    setTheme(theme === "dark" ? "light" : "dark");
  }

  /** Settings-page entry point: "light" | "dark" | "system". Unlike
   * setTheme, choosing "system" clears the explicit preference so the
   * app resumes following the OS setting live. */
  function setMode(nextMode) {
    setModeState(nextMode);
    if (nextMode === "system") {
      setHasExplicitPreference(false);
      window.localStorage.removeItem(STORAGE_KEY);
      window.localStorage.setItem(MODE_STORAGE_KEY, "system");
      setThemeState(getSystemTheme());
    } else {
      setTheme(nextMode);
    }
  }

  function setAccent(nextAccent) {
    if (!ACCENT_OPTIONS.some((o) => o.value === nextAccent)) return;
    setAccentState(nextAccent);
  }

  function setDensity(nextDensity) {
    setDensityState(nextDensity === "compact" ? "compact" : "comfortable");
  }

  const value = useMemo(
    () => ({ theme, setTheme, toggleTheme, mode, setMode, accent, setAccent, density, setDensity }),
    [theme, mode, accent, density]
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return context;
}
