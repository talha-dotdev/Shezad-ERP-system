import { formatCompactNumber } from "../../../utils/formatCurrency.js";
import "./InventoryItemsDonut.css";

const SIZE = 160;
const STROKE = 22;
const RADIUS = (SIZE - STROKE) / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

// Fixed, theme-aware palette (all real design tokens, not hardcoded hex)
// so slices stay distinguishable across every accent preset and both
// light/dark themes — cycles if there are more categories than colors.
const PALETTE = [
  "var(--info)",
  "var(--violet)",
  "var(--success)",
  "var(--warning)",
  "var(--accent)",
  "var(--error)",
];

/**
 * Dependency-free donut chart, same hand-rolled-SVG approach as
 * ChartPlaceholder.jsx (no recharts/chart.js in this project). Data comes
 * straight from useDashboardData's charts.inventoryByItem, itself read
 * from apps.inventory's /overview action's top_items_breakdown field — a
 * real Stock-quantity aggregation grouped by concrete item (e.g.
 * "Copper", "Aluminium"), not by category. The backend already caps this
 * at the top 5 items by on-hand quantity plus a 6th "Others" slice
 * summing everything else, so this component always just renders
 * whatever rows it's handed (typically 6) rather than doing its own
 * top-N/grouping logic.
 */
export default function InventoryItemsDonut({ data }) {
  const rows = data || [];
  const total = rows.reduce((sum, r) => sum + r.value, 0);

  if (rows.length === 0 || total <= 0) {
    return (
      <div className="inventory-donut">
        <div className="inventory-donut__header">
          <h3 className="inventory-donut__title">Top Inventory Items</h3>
          <p className="inventory-donut__subtitle">Most-stocked items by quantity</p>
        </div>
        <div className="inventory-donut__empty">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <circle cx="10" cy="10" r="7" />
            <path d="M10 3v7l5 3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <p>No stock yet</p>
        </div>
      </div>
    );
  }

  let cumulative = 0;
  const segments = rows.map((row, i) => {
    const fraction = row.value / total;
    const dash = fraction * CIRCUMFERENCE;
    const offset = cumulative * CIRCUMFERENCE;
    cumulative += fraction;
    return {
      ...row,
      color: PALETTE[i % PALETTE.length],
      dashArray: `${dash} ${CIRCUMFERENCE - dash}`,
      dashOffset: -offset,
      pct: Math.round(fraction * 100),
    };
  });

  return (
    <div className="inventory-donut">
      <div className="inventory-donut__header">
        <h3 className="inventory-donut__title">Top Inventory Items</h3>
        <p className="inventory-donut__subtitle">Most-stocked items by quantity</p>
      </div>

      <div className="inventory-donut__body">
        <svg
          className="inventory-donut__svg"
          viewBox={`0 0 ${SIZE} ${SIZE}`}
          role="img"
          aria-label="Inventory distribution by item"
        >
          <circle
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            fill="none"
            stroke="var(--surface-alt)"
            strokeWidth={STROKE}
          />
          {segments.map((seg) => (
            <circle
              key={seg.label}
              cx={SIZE / 2}
              cy={SIZE / 2}
              r={RADIUS}
              fill="none"
              stroke={seg.color}
              strokeWidth={STROKE}
              strokeDasharray={seg.dashArray}
              strokeDashoffset={seg.dashOffset}
              transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
              strokeLinecap={rows.length > 1 ? "butt" : "round"}
            />
          ))}
          <text x={SIZE / 2} y={SIZE / 2 - 4} textAnchor="middle" className="inventory-donut__center-value">
            {formatCompactNumber(total)}
          </text>
          <text x={SIZE / 2} y={SIZE / 2 + 14} textAnchor="middle" className="inventory-donut__center-label">
            units
          </text>
        </svg>

        <ul className="inventory-donut__legend">
          {segments.map((seg) => (
            <li key={seg.label} className="inventory-donut__legend-row">
              <span className="inventory-donut__legend-dot" style={{ background: seg.color }} aria-hidden="true" />
              <span className="inventory-donut__legend-label">{seg.label}</span>
              <span className="inventory-donut__legend-pct">{seg.pct}%</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
