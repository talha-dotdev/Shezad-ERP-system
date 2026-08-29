# Reports Module — Polish Patch (v2)

Fixes/additions only, per your brief — no calculations, filters, or
other modules touched. This is a drop-in replacement for the whole
`apps/reports/` folder and `frontend/src/features/reports/` folder from
the first delivery, plus two small `apps/core` changes.

## What changed and why

**1. Printed/exported header + footer (Sections 1, 3, 7)**
- PDF: a real letterhead (company name, address, phone/email) is now
  drawn on every page via a canvas header/footer callback, not just
  written once into page-1 content. "Made by Talha" is likewise on
  every page, plus a page number and generated-at timestamp.
- Browser Print: added a ReportPrintHeader/ReportPrintFooter pair
  (components/ReportPrintChrome.jsx) that's invisible on screen and
  only renders in @media print — so the on-screen Print button now
  shows the same letterhead as the PDF export, while sidebar/topbar/
  filters stay hidden (that part was already working).
- Company address/phone/email come from Organization — see the schema
  note below.

**2 & 3. PDF content getting cut off**
- Wide tables (Sales/Purchase Register, Payment Report, etc, 7+
  columns) now auto-switch the whole PDF to landscape A4 instead of
  squeezing into portrait. Tested this with a 9-column, 60-row table:
  it correctly rendered landscape across 8 pages, with the letterhead
  and footer repeating on all 8 and the table's header row repeating
  via repeatRows=1.
- Every cell already renders as a wrapped Paragraph, not raw text, so
  long reason/notes/description text wraps within its column instead
  of overlapping the next one.
- One thing worth flagging honestly: Reports doesn't currently embed
  any chart images in the PDF, every export is tables + KPI cards,
  never a rendered chart. So there wasn't an actual chart-cutoff bug
  to reproduce in what was built. Defensive auto-scaling image support
  was still added to exporters.build_pdf() (an optional "image" key
  per section that proportionally fits itself to the page) in case
  this was about a chart elsewhere in the UI, or for adding chart
  images to Reports later. If a specific chart is getting cut off
  somewhere, send a screenshot and I'll fix that exact spot.

**4. Employee statement profile picture (Section 4)**
- Employee.photo (already existed on the model) now gets attached to
  the PDF/Excel employee statement, positioned top-right of the
  letterhead / near the top of the sheet. Missing or unreadable photo
  file -> silently skipped, never breaks the report (tested this exact
  case with a nonexistent file path, confirmed no exception).
- On screen, the Statements page also shows the employee's photo next
  to their name once selected, and reuses it as the print header photo.

**5 & 6. Employee statement daily vs. monthly detail (Sections 5-6)**
- New apps.reports.services.get_employee_statement_for_reports():
  <=31 days -> same day-by-day rows as before (delegates straight to
  apps.khata.services.get_employee_statement, unchanged). >31 days ->
  reads EmployeeLedgerEntry directly and groups by calendar month,
  producing Total Earnings / Salary Payments / Advances / Bonuses /
  Overtime / Fines / Deductions / Adjustments / Closing Balance per
  month.
- Important: apps.khata.services.get_employee_statement itself was NOT
  touched, that function is shared with the Khata module's own
  Employee Khata page, and changing it would have changed behavior
  there too. The monthly grouping lives entirely in apps.reports, so
  Khata's own employee statement page is completely unaffected.
- Built real fixture data (an employee with 8 ledger entries spanning
  June-August, including a mixed-direction Adjustment) and verified:
  the monthly closing balance for each month, and the final balance,
  matched the manually-computed running balance exactly. One
  correction made along the way: Adjustment entries can go either
  direction (a correction that increases OR decreases what's owed), so
  a flat sum would've hidden the net effect; the monthly total now
  nets them by direction instead of just adding magnitudes.

## Organization letterhead fields — a schema note

Organization had no address/phone/email fields at all, and the brief's
own wording is "[Company Address] / [contact info] if already
available" — so rather than hardcoding a fake address, three optional
fields (address, phone, email, all blank=True) were added to
Organization via a small additive migration
(apps/core/migrations/0003_organization_letterhead_fields.py), and
registered in the Django admin so they can be filled in immediately
without needing a new settings screen. Until filled in, the printed/
exported header just shows the company name with no blank lines
underneath — nothing invented.

## Install

1. Overwrite apps/reports/ entirely with this folder's version.
2. Copy apps/core/migrations/0003_organization_letterhead_fields.py in.
3. Merge apps/core/models.py (added 3 fields to Organization) and
   apps/core/admin.py (added those 3 fields to the admin form) — diffs
   are small and clearly scoped to just those fields.
4. Run:
   ```
   python manage.py migrate
   ```
5. Go to /admin/ -> Organizations -> your org -> fill in Address/Phone/
   Email so the letterhead has something to show.
6. Overwrite frontend/src/features/reports/ entirely with this folder's
   version, and overwrite frontend/src/api/reportsService.js.
7. No new npm packages, no changes to App.jsx/Sidebar.jsx needed, same
   routes/imports as before.

## What was verified before sending this

- manage.py check — 0 issues.
- makemigrations core --check / makemigrations reports --check — both
  report "No changes detected" (the migrations fully capture the model
  change, no drift).
- Full migrate against a clean throwaway DB — every migration applies
  in order with no errors.
- Generated real PDFs and inspected them programmatically (page count,
  page dimensions, extracted text) to confirm: landscape kicks in only
  for wide tables, the letterhead + "Made by Talha" appear on literally
  every page of an 8-page document, and a missing employee photo
  doesn't crash generation.
- Built real employee ledger fixture data and confirmed the monthly
  aggregation's numbers (including the signed Adjustment fix) match a
  hand-computed running balance exactly.
- pyflakes clean, full vite build clean (all 9 report pages compile).
