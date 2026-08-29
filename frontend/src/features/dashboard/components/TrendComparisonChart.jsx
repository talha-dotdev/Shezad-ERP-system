import { useId, useState } from "react";
import { formatCompactNumber } from "../../../utils/formatCurrency.js";
import "./ChartPlaceholder.css";
import "./TrendComparisonChart.css";

const WIDTH = 320;
const HEIGHT = 150;
const PADDING_X = 8;
const PADDING_TOP = 14;
const PADDING_BOTTOM = 10;
const GRID_ROWS = 3;

/**
 * Two-series comparison chart (Sales vs Purchases). Takes the exact same
 * salesTrend/purchasesTrend arrays useDashboardData already builds for
 * ChartsSection's individual sparklines — both are bucketed over the
 * same trailing-day window, so overlaying them here is a pure frontend
 * composition of data already on the page, not a new API call.
 * Renders nothing (parent shows its own empty state) unless at least
 * one series has real points.
 */
export default function TrendComparisonChart({ title, seriesA, seriesB, labelA, labelB, accentA = "var(--accent)", accentB = "var(--primary)" }) {
  const gradientId = useId();
  const [hoverIndex, setHoverIndex] = useState(null);

  const a = seriesA || [];
  const b = seriesB || [];
  const length = Math.max(a.length, b.length);

  if (length === 0) {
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

  const allValues = [...a.map((d) => d.value), ...b.map((d) => d.value)];
  const max = Math.max(...allValues, 0);
  const min = Math.min(...allValues, 0);
  const range = max - min || 1;

  const usableWidth = WIDTH - PADDING_X * 2;
  const usableHeight = HEIGHT - PADDING_TOP - PADDING_BOTTOM;
  const step = length > 1 ? usableWidth / (length - 1) : 0;
  const baselineY = PADDING_TOP + usableHeight;

  function toPoints(series) {
    return series.map((d, i) => ({
      x: PADDING_X + i * step,
      y: PADDING_TOP + usableHeight - ((d.value - min) / range) * usableHeight,
      ...d,
    }));
  }

  const pointsA = toPoints(a);
  const pointsB = toPoints(b);
  const labels = (a.length >= b.length ? a : b).map((d) => d.label);

  const gridLines = Array.from({ length: GRID_ROWS + 1 }, (_, i) => PADDING_TOP + (usableHeight / GRID_ROWS) * i);

  function handleMove(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const relX = ((event.clientX - rect.left) / rect.width) * WIDTH;
    let closest = 0;
    let closestDist = Infinity;
    (pointsA.length ? pointsA : pointsB).forEach((p, i) => {
      const dist = Math.abs(p.x - relX);
      if (dist < closestDist) {
        closestDist = dist;
        closest = i;
      }
    });
    setHoverIndex(closest);
  }

  const hoveredA = hoverIndex !== null ? pointsA[hoverIndex] : null;
  const hoveredB = hoverIndex !== null ? pointsB[hoverIndex] : null;
  const hoverX = hoveredA?.x ?? hoveredB?.x;

  return (
    <div className="chart-placeholder">
      <div className="chart-placeholder__header">
        <h3 className="chart-placeholder__title">{title}</h3>
        <span className="trend-comparison__legend">
          <span className="trend-comparison__legend-item">
            <span className="trend-comparison__dot" style={{ background: accentA }} />
            {labelA}
          </span>
          <span className="trend-comparison__legend-item">
            <span className="trend-comparison__dot" style={{ background: accentB }} />
            {labelB}
          </span>
        </span>
      </div>

      <svg
        className="chart-placeholder__svg"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={`${title} comparison chart`}
        onMouseMove={handleMove}
        onMouseLeave={() => setHoverIndex(null)}
      >
        <defs>
          <linearGradient id={`${gradientId}-a`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={accentA} stopOpacity="0.16" />
            <stop offset="100%" stopColor={accentA} stopOpacity="0" />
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

        {pointsA.length > 0 && (
          <>
            <polygon
              points={`${PADDING_X},${baselineY} ${pointsA.map((p) => `${p.x},${p.y}`).join(" ")} ${WIDTH - PADDING_X},${baselineY}`}
              fill={`url(#${gradientId}-a)`}
            />
            <polyline
              points={pointsA.map((p) => `${p.x},${p.y}`).join(" ")}
              fill="none"
              stroke={accentA}
              strokeWidth="2.25"
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          </>
        )}

        {pointsB.length > 0 && (
          <polyline
            points={pointsB.map((p) => `${p.x},${p.y}`).join(" ")}
            fill="none"
            stroke={accentB}
            strokeWidth="2"
            strokeDasharray="4 3"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        )}

        {pointsA.map((p, i) => (
          <circle key={`a-${i}`} cx={p.x} cy={p.y} r="2.4" fill={accentA} opacity="0.9" />
        ))}
        {pointsB.map((p, i) => (
          <circle key={`b-${i}`} cx={p.x} cy={p.y} r="2.4" fill={accentB} opacity="0.9" />
        ))}

        {hoverX !== undefined && (
          <line x1={hoverX} y1={PADDING_TOP} x2={hoverX} y2={baselineY} stroke="var(--text-muted)" strokeWidth="1" strokeDasharray="3 3" opacity="0.4" />
        )}
      </svg>

      <div className="chart-placeholder__tooltip-row">
        {hoveredA || hoveredB ? (
          <span className="chart-placeholder__tooltip">
            <strong>{(hoveredA || hoveredB).label}</strong>
            {hoveredA ? ` · ${labelA} ${formatCompactNumber(hoveredA.value)}` : ""}
            {hoveredB ? ` · ${labelB} ${formatCompactNumber(hoveredB.value)}` : ""}
          </span>
        ) : (
          <span className="chart-placeholder__tooltip chart-placeholder__tooltip--placeholder">
            Hover to compare a day
          </span>
        )}
      </div>

      <div className="chart-placeholder__labels">
        {labels.map((label, i) => (
          <span key={`${label}-${i}`}>{label}</span>
        ))}
      </div>
    </div>
  );
}
