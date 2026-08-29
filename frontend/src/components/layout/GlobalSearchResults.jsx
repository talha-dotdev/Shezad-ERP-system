import { Link } from "react-router-dom";
import "./GlobalSearchResults.css";

/**
 * Renders directly under the header's SearchBox (see DashboardLayout.jsx
 * passing this as the `dropdown` prop). Purely presentational — all the
 * actual querying happens in useGlobalSearch.js. onSelect is called with
 * no args just to let the parent close the dropdown / blur the input
 * after a click, same pattern used for onNavigate throughout Sidebar.
 */
export default function GlobalSearchResults({ isLoading, hasQuery, sections, onSelect }) {
  if (!hasQuery) return null;

  return (
    <div
      className="global-search-results"
      role="listbox"
      // Without this, clicking a result first fires the search input's
      // onBlur (mousedown always shifts focus before click fires), which
      // starts closing this dropdown — and depending on timing that can
      // remove the <Link> out from under the click before its onClick
      // (the actual navigation) ever runs, so nothing happens unless the
      // person presses Enter instead. Blocking the default mousedown
      // action here keeps the input focused and this dropdown mounted
      // through the whole click, so the Link's own click handler always
      // gets to fire normally.
      onMouseDown={(event) => event.preventDefault()}
    >
      {isLoading && (!sections || sections.length === 0) && (
        <p className="global-search-results__status">Searching…</p>
      )}

      {!isLoading && (!sections || sections.length === 0) && (
        <p className="global-search-results__status">No matches across Customers, Suppliers, Inventory, Sales, Purchases, or Employees.</p>
      )}

      {sections && sections.length > 0 && (
        <div className="global-search-results__list">
          {sections.map((section) => (
            <div className="global-search-results__group" key={section.key}>
              <p className="global-search-results__group-label">{section.label}</p>
              {section.items.map((item) => (
                <Link
                  key={item.id}
                  to={item.to}
                  className="global-search-results__item"
                  onClick={onSelect}
                >
                  <span className="global-search-results__item-title">{item.title}</span>
                  {item.subtitle && (
                    <span className="global-search-results__item-subtitle">{item.subtitle}</span>
                  )}
                </Link>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
