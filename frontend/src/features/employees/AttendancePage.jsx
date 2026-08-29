import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import { createAttendance, getTodaySummary, updateAttendance } from "../../api/employeesService.js";
import EmployeesTabs from "./EmployeesTabs.jsx";
import "./AttendancePage.css";

const STATUS_OPTIONS = [
  { value: "present", label: "Present" },
  { value: "late", label: "Late" },
  { value: "absent", label: "Absent" },
  { value: "half_day", label: "Half Day" },
  { value: "leave", label: "Leave" },
];

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

/**
 * The scrap yard owner/manager mainly needs: "who came today, who was
 * late, who was absent" (module brief). This dashboard is the answer —
 * summary tiles plus a per-employee row where check-in/check-out/status
 * can be set directly, backed by Attendance.today_summary (see
 * apps/employees/views.py AttendanceViewSet.today_summary). Employees
 * with no attendance row yet for the selected day show as "Not marked"
 * rather than being silently counted as absent — a manager marks
 * absence explicitly, same reasoning as the backend endpoint.
 */
export default function AttendancePage() {
  const { showToast } = useToast();

  const [date, setDate] = useState(todayIso());
  const [summary, setSummary] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  // Per-employee-id draft edits: { [employee_id]: { status, check_in, check_out } }
  const [drafts, setDrafts] = useState({});
  const [savingId, setSavingId] = useState(null);
  const [rowError, setRowError] = useState({});

  const fetchSummary = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getTodaySummary(date);
      setSummary(result);
      setDrafts({});
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load attendance."));
    } finally {
      setIsLoading(false);
    }
  }, [date]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  function draftFor(row) {
    return (
      drafts[row.employee_id] || {
        status: row.status || "present",
        check_in: row.check_in ? row.check_in.slice(0, 5) : "",
        check_out: row.check_out ? row.check_out.slice(0, 5) : "",
      }
    );
  }

  function updateDraft(employeeId, patch) {
    setDrafts((current) => ({
      ...current,
      [employeeId]: { ...draftFor({ employee_id: employeeId, ...current[employeeId] }), ...patch },
    }));
  }

  async function handleSaveRow(row) {
    const draft = draftFor(row);
    setRowError((current) => ({ ...current, [row.employee_id]: "" }));
    setSavingId(row.employee_id);
    try {
      const payload = {
        employee: row.employee_id,
        date,
        status: draft.status,
        check_in: draft.check_in || null,
        check_out: draft.check_out || null,
      };
      if (row.attendance_id) {
        await updateAttendance(row.attendance_id, payload);
      } else {
        await createAttendance(payload);
      }
      showToast(`Attendance saved for ${row.employee_name}.`);
      await fetchSummary();
    } catch (err) {
      setRowError((current) => ({
        ...current,
        [row.employee_id]: getApiErrorMessage(err, "Couldn't save attendance."),
      }));
    } finally {
      setSavingId(null);
    }
  }

  const rows = summary?.employees || [];

  return (
    <div className="attendance-page">
      <EmployeesTabs />
      <div className="attendance-page__header">
        <div>
          <h1 className="attendance-page__title">Attendance</h1>
          <p className="attendance-page__subtitle">Who came in, who's late, who hasn't shown up</p>
        </div>
        <Link to="/employees/attendance/history" className="attendance-page__history-link">
          View Attendance History &rarr;
        </Link>
      </div>

      <div className="attendance-page__toolbar">
        <label htmlFor="attendance-date" style={{ fontSize: 13, fontWeight: 600, color: "var(--text-secondary)" }}>
          Date
        </label>
        <input
          id="attendance-date"
          type="date"
          className="form-input"
          value={date}
          max={todayIso()}
          onChange={(event) => setDate(event.target.value)}
        />
      </div>

      {error && <p className="attendance-page__error">{error}</p>}

      {!error && summary && (
        <div className="attendance-page__stats">
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.total_employees}</div>
            <div className="attendance-page__stat-label">Total</div>
          </div>
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.present}</div>
            <div className="attendance-page__stat-label">Present</div>
          </div>
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.late}</div>
            <div className="attendance-page__stat-label">Late</div>
          </div>
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.absent}</div>
            <div className="attendance-page__stat-label">Absent</div>
          </div>
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.on_leave}</div>
            <div className="attendance-page__stat-label">On Leave</div>
          </div>
          <div className="attendance-page__stat">
            <div className="attendance-page__stat-value">{summary.not_marked}</div>
            <div className="attendance-page__stat-label">Not Marked</div>
          </div>
        </div>
      )}

      <div className="attendance-page__table-card">
        {!error && isLoading && (
          <div className="attendance-page__loading">
            {Array.from({ length: 5 }).map((_, index) => (
              <div className="attendance-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && rows.length === 0 && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <circle cx="7.2" cy="6.2" r="2.7" />
              <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">No active employees yet</p>
            <p className="empty-state__detail">Add employees first, then come back here to mark attendance.</p>
          </div>
        )}

        {!error && !isLoading && rows.length > 0 && (
          <div className="attendance-page__table-wrap">
            <table className="attendance-page__table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Department</th>
                  <th>Check-in</th>
                  <th>Check-out</th>
                  <th>Status</th>
                  <th className="attendance-page__col-actions">Save</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => {
                  const draft = draftFor(row);
                  return (
                    <tr key={row.employee_id}>
                      <td data-label="Employee">
                        {row.employee_name}
                        <div style={{ fontSize: 11.5, color: "var(--text-secondary)" }}>{row.employee_code}</div>
                      </td>
                      <td data-label="Department">{row.department || "\u2014"}</td>
                      <td data-label="Check-in">
                        <input
                          type="time"
                          className="form-input attendance-page__row-time"
                          value={draft.check_in}
                          onChange={(event) => updateDraft(row.employee_id, { check_in: event.target.value })}
                        />
                      </td>
                      <td data-label="Check-out">
                        <input
                          type="time"
                          className="form-input attendance-page__row-time"
                          value={draft.check_out}
                          onChange={(event) => updateDraft(row.employee_id, { check_out: event.target.value })}
                        />
                      </td>
                      <td data-label="Status">
                        <select
                          className="form-select attendance-page__row-status"
                          value={draft.status}
                          onChange={(event) => updateDraft(row.employee_id, { status: event.target.value })}
                        >
                          {STATUS_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="attendance-page__col-actions" data-label="Save">
                        <div className="attendance-page__row-controls">
                          <button
                            type="button"
                            className="btn btn--secondary btn--sm"
                            disabled={savingId === row.employee_id}
                            onClick={() => handleSaveRow(row)}
                          >
                            {savingId === row.employee_id ? "Saving..." : row.attendance_id ? "Update" : "Mark"}
                          </button>
                        </div>
                        {rowError[row.employee_id] && (
                          <div style={{ color: "var(--error)", fontSize: 11.5, marginTop: 4 }}>
                            {rowError[row.employee_id]}
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
