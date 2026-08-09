import { createContext, useContext, useEffect, useMemo, useState } from "react";

/**
 * Global Light/Dark theme system — UI concern only. Completely separate
 * from AuthContext: no auth state, tokens, or user data lives here, and
 * nothing here calls the API. Mirrors the inline snippet in index.html so
 * the very first render already has the right value (no flash).
 *
 * Preference order:
 *   1. Explicit choice the user made before (localStorage)
 *   2. The operating system's `prefers-color-scheme`
 *   3. "light" as a last-resort default
 *
 * Once the user toggles the theme here, that choice is saved and takes
 * over from the OS preference for future visits. Until they do, the app
 * keeps following the OS setting live if it changes.
 */
const STORAGE_KEY = "shezad-erp-theme";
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

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(() => getStoredTheme() || getSystemTheme());
  const [hasExplicitPreference, setHasExplicitPreference] = useState(() => getStoredTheme() !== null);

  // Reflect the current theme on <html data-theme="..."> so every CSS
  // variable defined in index.css (and every component that consumes
  // them) updates at once.
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  // Follow the OS theme live, but only while the user hasn't made an
  // explicit choice of their own.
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
    setHasExplicitPreference(true);
    window.localStorage.setItem(STORAGE_KEY, nextTheme);
  }

  function toggleTheme() {
    setTheme(theme === "dark" ? "light" : "dark");
  }

  const value = useMemo(() => ({ theme, setTheme, toggleTheme }), [theme]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return context;
}
