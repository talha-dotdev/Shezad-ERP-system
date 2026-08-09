import { useState } from "react";
import "./SearchBox.css";

/**
 * Presentational search input. Deliberately uncontrolled-from-outside for
 * now (Phase 2 has nothing to search against yet) — accepts onChange so
 * a future sprint can wire it to real search without changing this
 * component's shape.
 *
 * UI-only addition: tracks its own text locally so it can show a clear
 * button and a focused state, while still calling the same onChange
 * prop the parent already relies on.
 */
export default function SearchBox({ placeholder = "Search...", onChange }) {
  const [value, setValue] = useState("");

  function handleChange(event) {
    setValue(event.target.value);
    onChange?.(event.target.value);
  }

  function handleClear() {
    setValue("");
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
        value={value}
        onChange={handleChange}
        aria-label={placeholder}
      />
      {value && (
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
    </div>
  );
}
