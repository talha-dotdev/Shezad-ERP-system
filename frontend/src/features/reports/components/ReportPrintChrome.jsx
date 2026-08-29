import useOrganizationInfo from "../hooks/useOrganizationInfo.js";
import useDocumentFooterText from "../../../hooks/useDocumentFooterText.js";

/**
 * Print-only company letterhead + report title, and a document footer
 * (Settings module Phase 2: text resolved from "documents.footer_text",
 * defaulting to "Made by Talha" — see useDocumentFooterText.js).
 * Invisible on screen —
 * .reports-print-chrome is display:none normally and only switches to
 * display:block inside @media print (ReportsShared.css) — so browser
 * printing of the on-screen report shows the same letterhead the PDF
 * export does, without cluttering the normal UI.
 *
 * Only the actual report/statement is meant to print (module brief
 * Section 15); sidebar/topbar/tabs/filters are separately hidden by
 * ReportsShared.css's existing @media print rules.
 */
export function ReportPrintHeader({ title, dateRangeLabel, meta = [], photoUrl }) {
  const org = useOrganizationInfo();

  return (
    <div className="reports-print-chrome">
      <div className="reports-print-header">
        <div className="reports-print-header__brand">
          {org?.logo_url && (
            <img src={org.logo_url} alt="" className="reports-print-header__logo" />
          )}
          <div>
            <p className="reports-print-header__company-name">{org?.name || ""}</p>
            {org?.address && <p className="reports-print-header__line">{org.address}</p>}
            {(org?.phone || org?.email) && (
              <p className="reports-print-header__line">{[org?.phone, org?.email].filter(Boolean).join(" · ")}</p>
            )}
          </div>
        </div>
        <div className="reports-print-header__meta">
          <p className="reports-print-header__title">{title}</p>
          <p className="reports-print-header__line">Period: {dateRangeLabel}</p>
          {meta.map(([label, value]) => (
            <p key={label} className="reports-print-header__line">{label}: {value}</p>
          ))}
        </div>
        {photoUrl && <img src={photoUrl} alt="" className="reports-print-header__photo" />}
      </div>
    </div>
  );
}

export function ReportPrintFooter() {
  const footerText = useDocumentFooterText();
  return (
    <div className="reports-print-chrome">
      <p className="reports-print-footer">{footerText}</p>
    </div>
  );
}
