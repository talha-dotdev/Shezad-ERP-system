import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getHistoryStats, listAttendance, listEmployees } from "../../api/employeesService.js";
import EmployeesTabs from "./EmployeesTabs.jsx";
import "./AttendanceHistoryPage.css";

const STATUS_LABELS = {
  present: "Present",
  late: "Late",
  absent: "Absent",
  half_day: "Half Day",
  leave: "Leave",
};

function firstOfMonthIso() {
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
}

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function formatTime(value) {
  if (!value) return "\u2014";
  return value.slice(0, 5);
}

/**
 * Lets a manager pick one employee and a date range and see their
 * attendance history plus simple monthly-style statistics — exactly the
 * two things the module brief asks for, nothing more (no analytics).
 * Backed by Attendance's normal list endpoint (?employee=&date_after=&
 * date_before=) plus the dedicated history-stats action for the summary
 * tiles (see apps/employees/views.py).
 */
export default function AttendanceHistoryPage() {
  const [employees, setEmployees] = useState([]);
  const [employeeId, setEmployeeId] = useState("");
  const [dateAfter, setDateAfter] = useState(firstOfMonthIso());
  const [dateBefore, setDateBefore] = useState(todayIso());

  const [records, setRecords] = useState([]);
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listEmployees({ page_size: 200, archived: "false", ordering: "full_name" })
      .then((result) => {
        const results = result.results || [];
        setEmployees(results);
        if (results.length > 0) setEmployeeId(results[0].id);
      })
      .catch(() => setEmployees([]));
  }, []);

  const fetchHistory = useCallback(async () => {
    if (!employeeId) return;
    setIsLoading(true);
    setError("");
    try {
      const [historyResult, statsResult] = await Promise.all([
        listAttendance({
          employee: employeeId,
          date_after: dateAfter || undefined,
          date_before: dateBefore || undefined,
          page_size: 200,
          ordering: "-date",
        }),
        getHistoryStats(employeeId, {
          date_after: dateAfter || undefined,
          date_before: dateBefore || undefined,
        }),
      ]);
      setRecords(historyResult.results || []);
      setStats(statsResult);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load attendance history."));
    } finally {
      setIsLoading(false);
    }
  }, [employeeId, dateAfter, dateBefore]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  return (
    <div className="attendance-history-page">
      <EmployeesTabs />
      <div className="attendance-history-page__header">
        <div>
          <h1 className="attendance-history-page__title">Attendance History</h1>
          <p className="attendance-history-page__subtitle">
            <Link to="/employees/attendance">&larr; Back to today's attendance</Link>
          </p>
        </div>
      </div>

      <div className="attendance-history-page__toolbar">
        <select
          className="form-select"
          value={employeeId}
          onChange={(event) => setEmployeeId(event.target.value)}
          aria-label="Select employee"
        >
          {employees.map((employee) => (
            <option key={employee.id} value={employee.id}>
              {employee.full_name} ({employee.employee_code})
            </option>
          ))}
        </select>
        <input
          type="date"
          className="form-input"
          value={dateAfter}
          max={dateBefore}
          onChange={(event) => setDateAfter(event.target.value)}
          aria-label="From date"
        />
        <span style={{ color: "var(--text-secondary)", fontSize: 13 }}>to</span>
        <input
          type="date"
          className="form-input"
          value={dateBefore}
          min={dateAfter}
          max={todayIso()}
          onChange={(event) => setDateBefore(event.target.value)}
          aria-label="To date"
        />
      </div>

      {error && <p className="attendance-history-page__error">{error}</p>}

      {!error && stats && (
        <div className="attendance-history-page__stats">
          <div className="attendance-history-page__stat">
            <div className="attendance-history-page__stat-value">{stats.present}</div>
            <div className="attendance-history-page__stat-label">Present</div>
          </div>
          <div className="attendance-history-page__stat">
            <div className="attendance-history-page__stat-value">{stats.late}</div>
            <div className="attendance-history-page__stat-label">Late</div>
          </div>
          <div className="attendance-history-page__stat">
            <div className="attendance-history-page__stat-value">{stats.absent}</div>
            <div className="attendance-history-page__stat-label">Absent</div>
          </div>
          <div className="attendance-history-page__stat">
            <div className="attendance-history-page__stat-value">{stats.half_day}</div>
            <div className="attendance-history-page__stat-label">Half Days</div>
          </div>
          <div className="attendance-history-page__stat">
            <div className="attendance-history-page__stat-value">{stats.leave}</div>
            <div className="attendance-history-page__stat-label">Leave Days</div>
          </div>
        </div>
      )}

      <div className="attendance-history-page__table-card">
        {!error && isLoading && (
          <div className="attendance-history-page__loading">
            {Array.from({ length: 5 }).map((_, index) => (
              <div className="attendance-history-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && records.length === 0 && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M4 4h12v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4Z" />
              <path d="M4 8h12" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">No attendance records in this range</p>
            <p className="empty-state__detail">Try widening the date range or picking a different employee.</p>
          </div>
        )}

        {!error && !isLoading && records.length > 0 && (
          <div className="attendance-history-page__table-wrap">
            <table className="attendance-history-page__table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Check-in</th>
                  <th>Check-out</th>
                  <th>Working Hours</th>
                  <th>Status</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td data-label="Date">{formatDate(record.date)}</td>
                    <td data-label="Check-in">{formatTime(record.check_in)}</td>
                    <td data-label="Check-out">{formatTime(record.check_out)}</td>
                    <td data-label="Working Hours">{record.working_hours ?? "\u2014"}</td>
                    <td data-label="Status">{STATUS_LABELS[record.status] || record.status}</td>
                    <td data-label="Notes">{record.notes || "\u2014"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
