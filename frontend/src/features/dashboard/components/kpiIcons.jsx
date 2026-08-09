/**
 * Small inline stroke icons for KPI cards, following the same pattern as
 * Sidebar.jsx (no icon library installed in this project).
 */
export const kpiIcons = {
  sales: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M3 4h2l1.3 9.2a1.6 1.6 0 0 0 1.6 1.4h6.4a1.6 1.6 0 0 0 1.6-1.3l1-6.3H6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="8.3" cy="17" r="1.1" />
      <circle cx="14.3" cy="17" r="1.1" />
    </svg>
  ),
  purchases: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M2.8 6.2 10 2.5l7.2 3.7L10 10z" />
      <path d="M2.8 6.2v7.6L10 17.5l7.2-3.7V6.2" />
    </svg>
  ),
  inventory: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <rect x="3" y="3" width="14" height="14" rx="1.5" />
      <path d="M3 8h14M8 3v14" />
    </svg>
  ),
  cash: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <rect x="2.5" y="5.5" width="15" height="9" rx="1.5" />
      <circle cx="10" cy="10" r="2.2" />
    </svg>
  ),
  receivable: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 17V6.5A1.5 1.5 0 0 1 5.5 5h9A1.5 1.5 0 0 1 16 6.5V17l-3-2-3 2-3-2z" strokeLinejoin="round" />
      <path d="M10 8.5v3M11.5 9.3h-3" strokeLinecap="round" />
    </svg>
  ),
  payable: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 17V6.5A1.5 1.5 0 0 1 5.5 5h9A1.5 1.5 0 0 1 16 6.5V17l-3-2-3 2-3-2z" strokeLinejoin="round" />
      <path d="M8.5 9.3h3" strokeLinecap="round" />
    </svg>
  ),
  profit: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M3 13.5 8 8.5 11.5 12 17 6.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M12.5 6.5H17v4.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  revenue: (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M4 17V9.5M9.6 17V4.5M15.2 17v-6.8" strokeLinecap="round" />
      <path d="M2.5 17h15" strokeLinecap="round" />
    </svg>
  ),
};
