import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import DetailSkeleton from "../../components/common/DetailSkeleton.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import {
  archiveEmployee,
  getEmployee,
  getEmployeeRecentAttendance,
  listEmployeeDocuments,
  restoreEmployee,
  uploadEmployeeDocument,
} from "../../api/employeesService.js";
import "./EmployeeDetailPage.css";

const STAT_LABELS = [
  { key: "present", label: "Present" },
  { key: "late", label: "Late" },
  { key: "absent", label: "Absent" },
  { key: "half_day", label: "Half Day" },
  { key: "leave", label: "Leave" },
];

const DOCUMENT_TYPE_LABELS = {
  cnic_copy: "CNIC Copy",
  employment_contract: "Employment Contract",
  other: "Other",
};

function formatTime(value) {
  if (!value) return "\u2014";
  return value.slice(0, 5);
}

export default function EmployeeDetailPage() {
  const { id } = useParams();
  const { showToast } = useToast();

  const [employee, setEmployee] = useState(null);
  const [recentAttendance, setRecentAttendance] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);
  const [actionError, setActionError] = useState("");

  const [docType, setDocType] = useState("cnic_copy");
  const [docFile, setDocFile] = useState(null);
  const [docError, setDocError] = useState("");
  const [isUploading, setIsUploading] = useState(false);

  const loadEmployee = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const [employeeData, attendanceData, documentsData] = await Promise.all([
        getEmployee(id),
        getEmployeeRecentAttendance(id),
        listEmployeeDocuments(id),
      ]);
      setEmployee(employeeData);
      setRecentAttendance(attendanceData || []);
      setDocuments(documentsData.results || documentsData || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this employee."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadEmployee();
  }, [loadEmployee]);

  async function handleConfirmToggle() {
    setActionError("");
    try {
      if (employee.is_deleted) {
        const updated = await restoreEmployee(id);
        setEmployee(updated);
      } else {
        await archiveEmployee(id);
        await loadEmployee();
      }
      setShowConfirm(false);
    } catch (err) {
      setActionError(getApiErrorMessage(err, "That action couldn't be completed."));
    }
  }

  async function handleUploadDocument(event) {
    event.preventDefault();
    if (!docFile) {
      setDocError("Choose a file first.");
      return;
    }
    setDocError("");
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("employee", id);
      formData.append("document_type", docType);
      formData.append("file", docFile);
      await uploadEmployeeDocument(formData);
      const documentsData = await listEmployeeDocuments(id);
      setDocuments(documentsData.results || documentsData || []);
      setDocFile(null);
      showToast("Document uploaded.");
    } catch (err) {
      setDocError(getApiErrorMessage(err, "Couldn't upload that document."));
    } finally {
      setIsUploading(false);
    }
  }

  if (isLoading) {
    return (
      <div className="employee-detail-page">
        <DetailSkeleton />
      </div>
    );
  }

  if (error || !employee) {
    return (
      <div className="employee-detail-page">
        <p className="employee-detail-page__breadcrumb">
          <Link to="/employees">Employees</Link>
        </p>
        <div className="employee-detail-page__error">{error || "Employee not found."}</div>
      </div>
    );
  }

  return (
    <div className="employee-detail-page">
      <p className="employee-detail-page__breadcrumb">
        <Link to="/employees">Employees</Link> / {employee.full_name}
      </p>

      <div className="employee-detail-page__header">
        <div className="employee-detail-page__identity">
          {employee.photo ? (
            <img className="employee-detail-page__avatar-img" src={employee.photo} alt="" />
          ) : (
            <span className="employee-detail-page__avatar" aria-hidden="true">
              {employee.full_name.slice(0, 1).toUpperCase()}
            </span>
          )}
          <div>
            <div className="employee-detail-page__name-row">
              <h1 className="employee-detail-page__name">{employee.full_name}</h1>
              <span className="employee-detail-page__code">{employee.employee_code}</span>
            </div>
            {employee.designation_name && (
              <p className="employee-detail-page__company">
                {employee.designation_name}
                {employee.department_name ? ` \u00b7 ${employee.department_name}` : ""}
              </p>
            )}
            <div className="employee-detail-page__badges">
              <StatusBadge variant="accent">{employee.employment_type.replace("_", " ")}</StatusBadge>
              {employee.is_deleted ? (
                <StatusBadge variant="neutral">Archived</StatusBadge>
              ) : employee.status === "active" ? (
                <StatusBadge variant="success">Active</StatusBadge>
              ) : (
                <StatusBadge variant="warning">Inactive</StatusBadge>
              )}
            </div>
          </div>
        </div>

        <div className="employee-detail-page__actions">
          <Link to={`/employees/${id}/khata`} className="btn btn--secondary">
            Salary / Khata
          </Link>
          <Link to={`/employees/${id}/edit`} className="btn btn--secondary">
            Edit
          </Link>
          <button type="button" className="btn btn--danger" onClick={() => setShowConfirm(true)}>
            {employee.is_deleted ? "Restore" : "Archive"}
          </button>
        </div>
      </div>

      <div className="employee-detail-page__grid">
        <section className="employee-detail-page__card">
          <h2 className="dashboard-section__title">Employee Information</h2>
          <dl className="employee-detail-page__facts">
            <div>
              <dt>Mobile</dt>
              <dd>{employee.mobile}</dd>
            </div>
            <div>
              <dt>WhatsApp</dt>
              <dd>{employee.whatsapp || "\u2014"}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{employee.email || "\u2014"}</dd>
            </div>
            <div>
              <dt>CNIC</dt>
              <dd>{employee.cnic || "\u2014"}</dd>
            </div>
            <div>
              <dt>City</dt>
              <dd>{employee.city || "\u2014"}</dd>
            </div>
            <div className="employee-detail-page__fact--wide">
              <dt>Address</dt>
              <dd>{employee.address || "\u2014"}</dd>
            </div>
          </dl>
        </section>

        <section className="employee-detail-page__card">
          <h2 className="dashboard-section__title">Employment</h2>
          <dl className="employee-detail-page__facts">
            <div>
              <dt>Department</dt>
              <dd>{employee.department_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Designation</dt>
              <dd>{employee.designation_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Joining Date</dt>
              <dd>{employee.joining_date ? formatDate(employee.joining_date) : "\u2014"}</dd>
            </div>
            <div>
              <dt>Supervisor</dt>
              <dd>{employee.supervisor_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Added By</dt>
              <dd>{employee.created_by?.full_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Added On</dt>
              <dd>{formatDate(employee.created_at)}</dd>
            </div>
          </dl>
        </section>

        <section className="employee-detail-page__card employee-detail-page__card--wide">
          <h2 className="dashboard-section__title">Attendance Summary (This Month)</h2>
          <div className="employee-detail-page__stats">
            {STAT_LABELS.map(({ key, label }) => (
              <div className="employee-detail-page__stat" key={key}>
                <div className="employee-detail-page__stat-value">{employee.attendance_summary?.[key] ?? 0}</div>
                <div className="employee-detail-page__stat-label">{label}</div>
              </div>
            ))}
          </div>
        </section>

        <section className="employee-detail-page__card employee-detail-page__card--wide">
          <h2 className="dashboard-section__title">Recent Attendance</h2>
          {recentAttendance.length === 0 ? (
            <p className="employee-detail-page__empty">No attendance records yet.</p>
          ) : (
            <table className="employee-detail-page__table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Check-in</th>
                  <th>Check-out</th>
                  <th>Working Hours</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentAttendance.map((record) => (
                  <tr key={record.id}>
                    <td>{formatDate(record.date)}</td>
                    <td>{formatTime(record.check_in)}</td>
                    <td>{formatTime(record.check_out)}</td>
                    <td>{record.working_hours ?? "\u2014"}</td>
                    <td>{record.status_display}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="employee-detail-page__card employee-detail-page__card--wide">
          <h2 className="dashboard-section__title">Documents</h2>
          {documents.length === 0 ? (
            <p className="employee-detail-page__empty">No documents uploaded yet.</p>
          ) : (
            documents.map((doc) => (
              <div className="employee-detail-page__doc-row" key={doc.id}>
                <div className="employee-detail-page__doc-info">
                  <div className="employee-detail-page__doc-type">
                    {DOCUMENT_TYPE_LABELS[doc.document_type] || doc.document_type}
                  </div>
                  <div className="employee-detail-page__doc-meta">
                    Uploaded {formatDate(doc.created_at)}
                    {doc.uploaded_by?.full_name ? ` by ${doc.uploaded_by.full_name}` : ""}
                  </div>
                </div>
                <a className="employee-detail-page__doc-link" href={doc.file} target="_blank" rel="noreferrer">
                  View
                </a>
              </div>
            ))
          )}

          <form className="employee-detail-page__upload-form" onSubmit={handleUploadDocument}>
            <select
              className="form-select"
              value={docType}
              onChange={(event) => setDocType(event.target.value)}
              disabled={isUploading}
            >
              <option value="cnic_copy">CNIC Copy</option>
              <option value="employment_contract">Employment Contract</option>
              <option value="other">Other</option>
            </select>
            <input
              type="file"
              onChange={(event) => setDocFile(event.target.files?.[0] || null)}
              disabled={isUploading}
            />
            <button type="submit" className="btn btn--secondary btn--sm" disabled={isUploading}>
              {isUploading ? "Uploading..." : "Upload"}
            </button>
            {docError && <span className="form-field__error">{docError}</span>}
          </form>
        </section>

        {employee.notes && (
          <section className="employee-detail-page__card employee-detail-page__card--wide">
            <h2 className="dashboard-section__title">Notes</h2>
            <p className="employee-detail-page__notes">{employee.notes}</p>
          </section>
        )}
      </div>

      <ConfirmDialog
        open={showConfirm}
        title={employee.is_deleted ? "Restore this employee?" : "Archive this employee?"}
        message={
          actionError ||
          (employee.is_deleted
            ? `${employee.full_name} will reappear in the active employees list.`
            : `${employee.full_name} will be hidden from the active list. You can restore them anytime.`)
        }
        confirmLabel={employee.is_deleted ? "Restore" : "Archive"}
        tone={employee.is_deleted ? "primary" : "danger"}
        onConfirm={handleConfirmToggle}
        onCancel={() => {
          setShowConfirm(false);
          setActionError("");
        }}
      />
    </div>
  );
}
