import { formatCompactNumber } from "../../../utils/formatCurrency.js";
import "./ChartPlaceholder.css";

const WIDTH = 320;
const HEIGHT = 140;
const PADDING = 12;

/**
 * Minimal, dependency-free trend chart. Renders either a line or a bar
 * chart from a plain [{label, value}] series using hand-computed SVG
 * geometry — no recharts/chart.js/etc. installed in this project, and
 * adding one for a Phase-2 placeholder visual isn't justified. If real,
 * richer charting is needed once live data is wired in, swapping this
 * component's internals for a library is a contained change — every
 * caller just passes {title, data, type}.
 */
export default function ChartPlaceholder({ title, data, type = "line", accent = "var(--accent)" }) {
  if (!data || data.length === 0) {
    return (
      <div className="chart-placeholder">
        <div className="chart-placeholder__header">
          <h3 className="chart-placeholder__title">{title}</h3>
        </div>
        <div className="chart-placeholder__empty">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
            <path d="M3 17V9.5M8 17V4.5M13 17v-6.8" strokeLinecap="round" />
            <path d="M2.5 17h15" strokeLinecap="round" />
          </svg>
          <p>No data yet</p>
        </div>
      </div>
    );
  }

  const values = data.map((d) => d.value);
  const max = Math.max(...values);
  const min = Math.min(...values, 0);
  const range = max - min || 1;

  const usableWidth = WIDTH - PADDING * 2;
  const usableHeight = HEIGHT - PADDING * 2;
  const step = data.length > 1 ? usableWidth / (data.length - 1) : 0;

  const points = data.map((d, i) => {
    const x = PADDING + i * step;
    const y = PADDING + usableHeight - ((d.value - min) / range) * usableHeight;
    return { x, y, ...d };
  });

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
  const areaPoints = `${PADDING},${PADDING + usableHeight} ${polylinePoints} ${WIDTH - PADDING},${PADDING + usableHeight}`;

  const latest = data[data.length - 1];
  const barWidth = data.length > 0 ? (usableWidth / data.length) * 0.55 : 0;

  return (
    <div className="chart-placeholder">
      <div className="chart-placeholder__header">
        <h3 className="chart-placeholder__title">{title}</h3>
        <span className="chart-placeholder__latest">{formatCompactNumber(latest.value)}</span>
      </div>

      <svg
        className="chart-placeholder__svg"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={`${title} trend chart`}
      >
        {type === "line" ? (
          <>
            <polygon points={areaPoints} fill={accent} opacity="0.12" />
            <polyline points={polylinePoints} fill="none" stroke={accent} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
            {points.map((p) => (
              <circle key={p.label} cx={p.x} cy={p.y} r="2.6" fill={accent} />
            ))}
          </>
        ) : (
          points.map((p) => (
            <rect
              key={p.label}
              x={p.x - barWidth / 2}
              y={p.y}
              width={barWidth}
              height={PADDING + usableHeight - p.y}
              rx="2"
              fill={accent}
              opacity="0.85"
            />
          ))
        )}
      </svg>

      <div className="chart-placeholder__labels">
        {data.map((d) => (
          <span key={d.label}>{d.label}</span>
        ))}
      </div>
    </div>
  );
}
