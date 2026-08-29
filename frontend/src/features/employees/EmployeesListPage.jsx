import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { archiveEmployee, listDepartments, listEmployees, restoreEmployee } from "../../api/employeesService.js";
import { useToast } from "../../context/ToastContext.jsx";
import EmployeesTabs from "./EmployeesTabs.jsx";
import "./EmployeesListPage.css";

const PAGE_SIZE = 20;

const STATUS_OPTIONS = [
  { value: "", label: "All statuses" },
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
];

const EMPLOYMENT_TYPE_OPTIONS = [
  { value: "", label: "All types" },
  { value: "full_time", label: "Full-time" },
  { value: "part_time", label: "Part-time" },
  { value: "contract", label: "Contract" },
];

function initials(name = "") {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("");
}

export default function EmployeesListPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [status, setStatus] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [archived, setArchived] = useState("false");
  const [page, setPage] = useState(1);

  const [departments, setDepartments] = useState([]);
  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [pendingArchive, setPendingArchive] = useState(null); // employee object
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    listDepartments({ page_size: 100, is_active: true })
      .then((result) => setDepartments(result.results || []))
      .catch(() => setDepartments([]));
  }, []);

  const fetchEmployees = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listEmployees({
        search: search || undefined,
        department: department || undefined,
        status: status || undefined,
        employment_type: employmentType || undefined,
        archived,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load employees."));
    } finally {
      setIsLoading(false);
    }
  }, [search, department, status, employmentType, archived, page]);

  useEffect(() => {
    const timer = setTimeout(fetchEmployees, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchEmployees]);

  useEffect(() => {
    setPage(1);
  }, [search, department, status, employmentType, archived]);

  async function handleConfirmArchive() {
    if (!pendingArchive) return;
    setActionError("");
    try {
      if (pendingArchive.is_deleted) {
        await restoreEmployee(pendingArchive.id);
        showToast(`${pendingArchive.full_name} restored.`);
      } else {
        await archiveEmployee(pendingArchive.id);
        showToast(`${pendingArchive.full_name} archived.`);
      }
      setPendingArchive(null);
      fetchEmployees();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    }
  }

  const employees = data.results || [];
  const hasResults = employees.length > 0;

  const activeFilterCount = useMemo(
    () => [department, status, employmentType].filter(Boolean).length,
    [department, status, employmentType]
  );

  return (
    <div className="employees-page">
      <EmployeesTabs />
      <div className="employees-page__header">
        <div>
          <h1 className="employees-page__title">Employees</h1>
          <p className="employees-page__subtitle">
            {data.count ?? 0} {archived === "true" ? "archived" : ""} employee
            {data.count === 1 ? "" : "s"}
            {activeFilterCount > 0 ? " \u00b7 filtered" : ""}
          </p>
        </div>
        <button type="button" className="btn btn--primary" onClick={() => navigate("/employees/new")}>
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
          </svg>
          Add Employee
        </button>
      </div>

      <div className="employees-page__toolbar">
        <SearchBox placeholder="Search by name, code, mobile, CNIC, city..." onChange={setSearch} />

        <select
          className="form-select employees-page__filter"
          value={department}
          onChange={(event) => setDepartment(event.target.value)}
          aria-label="Filter by department"
        >
          <option value="">All departments</option>
          {departments.map((dept) => (
            <option key={dept.id} value={dept.id}>
              {dept.name}
            </option>
          ))}
        </select>

        <select
          className="form-select employees-page__filter"
          value={employmentType}
          onChange={(event) => setEmploymentType(event.target.value)}
          aria-label="Filter by employment type"
        >
          {EMPLOYMENT_TYPE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <select
          className="form-select employees-page__filter"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
          aria-label="Filter by status"
        >
          {STATUS_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <select
          className="form-select employees-page__filter"
          value={archived}
          onChange={(event) => setArchived(event.target.value)}
          aria-label="Filter by archived state"
        >
          <option value="false">Active list</option>
          <option value="true">Archived</option>
          <option value="all">All</option>
        </select>
      </div>

      <div className="employees-page__table-card">
        {error && <p className="employees-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="employees-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="employees-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <circle cx="7.2" cy="6.2" r="2.7" />
              <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">
              {search || activeFilterCount > 0 ? "No matching employees" : "No employees yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Add your first employee to start tracking attendance."}
            </p>
            {!(search || activeFilterCount > 0) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/employees/new")}>
                Add Employee
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="employees-page__table-wrap">
              <table className="employees-page__table">
                <thead>
                  <tr>
                    <th>Employee ID</th>
                    <th>Name</th>
                    <th>Department</th>
                    <th>Designation</th>
                    <th>Mobile</th>
                    <th>Status</th>
                    <th>Joining Date</th>
                    <th className="employees-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {employees.map((employee) => (
                    <tr key={employee.id}>
                      <td data-label="Employee ID">{employee.employee_code}</td>
                      <td data-label="Name">
                        <div className="employees-page__avatar">
                          {employee.photo ? (
                            <img className="employees-page__avatar-img" src={employee.photo} alt="" />
                          ) : (
                            <span className="employees-page__avatar-fallback">{initials(employee.full_name)}</span>
                          )}
                          <Link to={`/employees/${employee.id}`} className="employees-page__name-link">
                            {employee.full_name}
                          </Link>
                        </div>
                      </td>
                      <td data-label="Department">{employee.department_name || "\u2014"}</td>
                      <td data-label="Designation">{employee.designation_name || "\u2014"}</td>
                      <td data-label="Mobile">{employee.mobile}</td>
                      <td data-label="Status">
                        {employee.is_deleted ? (
                          <StatusBadge variant="neutral">Archived</StatusBadge>
                        ) : employee.status === "active" ? (
                          <StatusBadge variant="success">Active</StatusBadge>
                        ) : (
                          <StatusBadge variant="warning">Inactive</StatusBadge>
                        )}
                      </td>
                      <td data-label="Joining Date">{employee.joining_date ? formatDate(employee.joining_date) : "\u2014"}</td>
                      <td className="employees-page__col-actions" data-label="Actions">
                        <div className="employees-page__row-actions">
                          <Link to={`/employees/${employee.id}/edit`} className="btn btn--secondary btn--sm">
                            Edit
                          </Link>
                          <button
                            type="button"
                            className="btn btn--danger btn--sm"
                            onClick={() => setPendingArchive(employee)}
                          >
                            {employee.is_deleted ? "Restore" : "Archive"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(pendingArchive)}
        title={pendingArchive?.is_deleted ? "Restore this employee?" : "Archive this employee?"}
        message={
          actionError ||
          (pendingArchive?.is_deleted
            ? `${pendingArchive?.full_name} will reappear in the active employees list.`
            : `${pendingArchive?.full_name} will be hidden from the active list. You can restore them anytime from the Archived filter.`)
        }
        confirmLabel={pendingArchive?.is_deleted ? "Restore" : "Archive"}
        tone={pendingArchive?.is_deleted ? "primary" : "danger"}
        onConfirm={handleConfirmArchive}
        onCancel={() => {
          setPendingArchive(null);
          setActionError("");
        }}
      />
    </div>
  );
}
