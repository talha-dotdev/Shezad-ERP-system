import "./StatusBadge.css";

/**
 * Small colored status pill — used anywhere a record has a status word
 * (active/inactive/archived, paid/credit/partial, etc). Kept generic and
 * variant-based (rather than baking in domain words) so every module
 * reuses this one component instead of each feature writing its own
 * badge CSS.
 */
export default function StatusBadge({ variant = "neutral", children }) {
  return <span className={`status-pill status-pill--${variant}`}>{children}</span>;
}
