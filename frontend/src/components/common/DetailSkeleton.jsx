import "./DetailSkeleton.css";

/**
 * Generic loading placeholder for detail/profile pages (Customer, Supplier,
 * Employee, Item, etc). Mirrors the shape of a typical detail layout —
 * breadcrumb, header with avatar, and a couple of fact-grid cards — so the
 * page doesn't jump from a blank/plain "Loading..." line into its real
 * layout. Uses the same shimmer animation as the list-page skeletons
 * (`skeleton-shimmer`) so loading states feel consistent app-wide.
 *
 * `cards` controls how many fact-grid card blocks are shown (most detail
 * pages render 2: a main info card and a stats/activity card).
 */
export default function DetailSkeleton({ cards = 2 }) {
  return (
    <div className="detail-skeleton" aria-busy="true" aria-label="Loading">
      <div className="detail-skeleton__breadcrumb" />

      <div className="detail-skeleton__header">
        <div className="detail-skeleton__avatar" />
        <div className="detail-skeleton__header-lines">
          <div className="detail-skeleton__line detail-skeleton__line--title" />
          <div className="detail-skeleton__line detail-skeleton__line--subtitle" />
        </div>
      </div>

      <div className="detail-skeleton__cards">
        {Array.from({ length: cards }).map((_, cardIndex) => (
          <div className="detail-skeleton__card" key={cardIndex}>
            <div className="detail-skeleton__line detail-skeleton__line--heading" />
            <div className="detail-skeleton__facts">
              {Array.from({ length: 4 }).map((__, rowIndex) => (
                <div className="detail-skeleton__fact" key={rowIndex}>
                  <div className="detail-skeleton__line detail-skeleton__line--label" />
                  <div className="detail-skeleton__line detail-skeleton__line--value" />
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
