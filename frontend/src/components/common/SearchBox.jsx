import { useState } from "react";
import "./SearchBox.css";

/**
 * Presentational search input. Accepts onChange so a parent can wire it
 * to real search without changing this component's shape — the global
 * header now does exactly that via useGlobalSearch (see
 * DashboardLayout.jsx), passing `value`/`onChange` in so this component
 * becomes controlled instead of tracking its own local-only text, plus
 * an optional `dropdown` node rendered directly under the input for
 * live results. Every other caller that doesn't pass `value` keeps
 * behaving exactly as before (uncontrolled, local state only).
 */
export default function SearchBox({ placeholder = "Search...", onChange, value, dropdown, onFocus, onBlur, onKeyDown }) {
  const isControlled = value !== undefined;
  const [localValue, setLocalValue] = useState("");
  const currentValue = isControlled ? value : localValue;

  function handleChange(event) {
    if (!isControlled) setLocalValue(event.target.value);
    onChange?.(event.target.value);
  }

  function handleClear() {
    if (!isControlled) setLocalValue("");
    onChange?.("");
  }

  return (
    <div className="search-box">
      <svg className="search-box__icon" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
        <circle cx="8.7" cy="8.7" r="5.7" />
        <path d="M17 17l-3.9-3.9" strokeLinecap="round" />
      </svg>
      <input
        type="text"
        className="search-box__input"
        placeholder={placeholder}
        value={currentValue}
        onChange={handleChange}
        onFocus={onFocus}
        onBlur={onBlur}
        onKeyDown={onKeyDown}
        aria-label={placeholder}
      />
      {currentValue && (
        <button
          type="button"
          className="search-box__clear"
          aria-label="Clear search"
          onClick={handleClear}
        >
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M5.5 5.5l9 9M14.5 5.5l-9 9" strokeLinecap="round" />
          </svg>
        </button>
      )}
      {dropdown}
    </div>
  );
}
