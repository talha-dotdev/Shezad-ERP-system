import "./Pagination.css";

/**
 * Prev/next pager with a "Showing X–Y of Z" summary. Generic over any
 * paginated list (Customers now; Suppliers/Inventory/etc. later) — takes
 * plain numbers and a callback rather than knowing anything about what
 * it's paginating.
 */
export default function Pagination({ page, pageSize, count, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(count / pageSize));
  const firstItem = count === 0 ? 0 : (page - 1) * pageSize + 1;
  const lastItem = Math.min(count, page * pageSize);

  return (
    <div className="pagination">
      <span className="pagination__summary">
        {count === 0 ? "No results" : `Showing ${firstItem}\u2013${lastItem} of ${count}`}
      </span>
      <div className="pagination__controls">
        <button
          type="button"
          disabled={page <= 1}
          aria-label="Previous page"
          onClick={() => onPageChange(page - 1)}
        >
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M12 4.5 6.5 10l5.5 5.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
        <span className="pagination__page">
          {page} <span className="pagination__page-sep">/</span> {totalPages}
        </span>
        <button
          type="button"
          disabled={page >= totalPages}
          aria-label="Next page"
          onClick={() => onPageChange(page + 1)}
        >
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M8 4.5 13.5 10 8 15.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </div>
    </div>
  );
}
