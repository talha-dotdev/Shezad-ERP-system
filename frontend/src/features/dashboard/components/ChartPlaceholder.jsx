import { useId, useState } from "react";
import { formatCompactNumber } from "../../../utils/formatCurrency.js";
import "./ChartPlaceholder.css";

const WIDTH = 320;
const HEIGHT = 150;
const PADDING_X = 8;
const PADDING_TOP = 14;
const PADDING_BOTTOM = 10;
const GRID_ROWS = 3;

/**
 * Dependency-free trend chart. Renders either a line or a bar chart from
 * a plain [{label, value}] series using hand-computed SVG geometry — no
 * recharts/chart.js installed in this project, and every number here
 * still comes straight from useDashboardData's real Sales/Purchase
 * aggregates (see ChartsSection). This pass adds gridlines, a gradient
 * fill, and an interactive hover tooltip on top of the same data/prop
 * contract ({title, data, type, accent}), so nothing upstream changed.
 */
export default function ChartPlaceholder({ title, data, type = "line", accent = "var(--accent)" }) {
  const gradientId = useId();
  const [hoverIndex, setHoverIndex] = useState(null);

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

  const usableWidth = WIDTH - PADDING_X * 2;
  const usableHeight = HEIGHT - PADDING_TOP - PADDING_BOTTOM;
  const step = data.length > 1 ? usableWidth / (data.length - 1) : 0;
  const baselineY = PADDING_TOP + usableHeight;

  const points = data.map((d, i) => {
    const x = PADDING_X + i * step;
    const y = PADDING_TOP + usableHeight - ((d.value - min) / range) * usableHeight;
    return { x, y, ...d };
  });

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
  const areaPoints = `${PADDING_X},${baselineY} ${polylinePoints} ${WIDTH - PADDING_X},${baselineY}`;

  const latest = data[data.length - 1];
  const first = data[0];
  const deltaPct = first.value !== 0 ? Math.round(((latest.value - first.value) / Math.abs(first.value)) * 100) : null;

  const barWidth = data.length > 0 ? (usableWidth / data.length) * 0.5 : 0;
  const hovered = hoverIndex !== null ? points[hoverIndex] : null;

  const gridLines = Array.from({ length: GRID_ROWS + 1 }, (_, i) => PADDING_TOP + (usableHeight / GRID_ROWS) * i);

  function handleMove(event) {
    const svg = event.currentTarget;
    const rect = svg.getBoundingClientRect();
    const relX = ((event.clientX - rect.left) / rect.width) * WIDTH;
    let closest = 0;
    let closestDist = Infinity;
    points.forEach((p, i) => {
      const dist = Math.abs(p.x - relX);
      if (dist < closestDist) {
        closestDist = dist;
        closest = i;
      }
    });
    setHoverIndex(closest);
  }

  return (
    <div className="chart-placeholder">
      <div className="chart-placeholder__header">
        <h3 className="chart-placeholder__title">{title}</h3>
        <span className="chart-placeholder__latest-wrap">
          <span className="chart-placeholder__latest">{formatCompactNumber(latest.value)}</span>
          {deltaPct !== null && (
            <span className={`chart-placeholder__delta chart-placeholder__delta--${deltaPct >= 0 ? "up" : "down"}`}>
              {deltaPct >= 0 ? "↑" : "↓"} {Math.abs(deltaPct)}%
            </span>
          )}
        </span>
      </div>

      <svg
        className="chart-placeholder__svg"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={`${title} trend chart`}
        onMouseMove={type === "line" ? handleMove : undefined}
        onMouseLeave={() => setHoverIndex(null)}
      >
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={accent} stopOpacity="0.28" />
            <stop offset="100%" stopColor={accent} stopOpacity="0" />
          </linearGradient>
        </defs>

        {gridLines.map((y, i) => (
          <line
            key={i}
            x1={PADDING_X}
            y1={y}
            x2={WIDTH - PADDING_X}
            y2={y}
            stroke="var(--surface-border)"
            strokeWidth="1"
            strokeDasharray={i === gridLines.length - 1 ? "0" : "3 4"}
          />
        ))}

        {type === "line" ? (
          <>
            <polygon points={areaPoints} fill={`url(#${gradientId})`} />
            <polyline
              points={polylinePoints}
              fill="none"
              stroke={accent}
              strokeWidth="2.25"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
            {points.map((p, i) => (
              <circle
                key={p.label}
                cx={p.x}
                cy={p.y}
                r={hoverIndex === i ? 4 : 2.6}
                fill={accent}
                stroke="var(--surface)"
                strokeWidth={hoverIndex === i ? 2 : 0}
                style={{ transition: "r 0.1s ease" }}
              />
            ))}
            {hovered && (
              <line
                x1={hovered.x}
                y1={PADDING_TOP}
                x2={hovered.x}
                y2={baselineY}
                stroke={accent}
                strokeWidth="1"
                strokeDasharray="3 3"
                opacity="0.5"
              />
            )}
          </>
        ) : (
          points.map((p, i) => (
            <rect
              key={p.label}
              x={p.x - barWidth / 2}
              y={p.y}
              width={barWidth}
              height={baselineY - p.y}
              rx="3"
              fill={accent}
              opacity={hoverIndex === i ? 1 : 0.82}
              onMouseEnter={() => setHoverIndex(i)}
              onMouseLeave={() => setHoverIndex(null)}
              style={{ transition: "opacity 0.12s ease" }}
            />
          ))
        )}
      </svg>

      <div className="chart-placeholder__tooltip-row">
        {hovered ? (
          <span className="chart-placeholder__tooltip">
            <strong>{hovered.label}</strong> · {formatCompactNumber(hovered.value)}
          </span>
        ) : (
          <span className="chart-placeholder__tooltip chart-placeholder__tooltip--placeholder">
            Hover to inspect a point
          </span>
        )}
      </div>

      <div className="chart-placeholder__labels">
        {data.map((d) => (
          <span key={d.label}>{d.label}</span>
        ))}
      </div>
    </div>
  );
}
