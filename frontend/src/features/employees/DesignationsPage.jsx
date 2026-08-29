import { useCallback, useEffect, useState } from "react";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { createDesignation, deactivateDesignation, listDesignations, updateDesignation } from "../../api/employeesService.js";
import EmployeesTabs from "./EmployeesTabs.jsx";
import "./DesignationsPage.css";

/**
 * Simple designation lookup management — same shape as
 * apps/inventory/features/WarehousesPage.jsx: list + create +
 * activate/deactivate, no separate edit screen. "Deactivate" (not
 * delete) matches the module brief ("Do not delete designations if
 * existing employees depend on them") and apps/employees/models.py's
 * Designation.is_active flag.
 */
export default function DesignationsPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canManage = hasPermission("employee.create") || hasPermission("employee.update");

  const [designations, setDesignations] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState({ name: "", description: "" });
  const [addError, setAddError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [pendingToggle, setPendingToggle] = useState(null);
  const [toggleError, setToggleError] = useState("");
  const [isToggling, setIsToggling] = useState(false);

  const fetchDesignations = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listDesignations({ page_size: 100, ordering: "name" });
      setDesignations(result?.results || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load designations."));
      setDesignations([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDesignations();
  }, [fetchDesignations]);

  async function handleAddDesignation() {
    if (!form.name.trim()) {
      setAddError("Designation name is required.");
      return;
    }
    setAddError("");
    setIsSaving(true);
    try {
      await createDesignation({ name: form.name.trim(), description: form.description.trim() });
      setAddOpen(false);
      setForm({ name: "", description: "" });
      showToast("Designation added.");
      fetchDesignations();
    } catch (err) {
      setAddError(getApiErrorMessage(err, "Couldn't create this designation."));
    } finally {
      setIsSaving(false);
    }
  }

  async function handleToggleConfirm() {
    if (!pendingToggle) return;
    setToggleError("");
    setIsToggling(true);
    try {
      if (pendingToggle.is_active) {
        await deactivateDesignation(pendingToggle.id);
      } else {
        await updateDesignation(pendingToggle.id, { is_active: true });
      }
      showToast(pendingToggle.is_active ? `${pendingToggle.name} was deactivated.` : `${pendingToggle.name} was activated.`);
      setPendingToggle(null);
      fetchDesignations();
    } catch (err) {
      setToggleError(getApiErrorMessage(err, "That action couldn't be completed."));
    } finally {
      setIsToggling(false);
    }
  }

  const hasResults = designations.length > 0;

  return (
    <div className="designations-page">
      <EmployeesTabs />
      <div className="designations-page__header">
        <div>
          <h1 className="designations-page__title">Designations</h1>
          <p className="designations-page__subtitle">
            {designations.length} designation{designations.length === 1 ? "" : "s"}
          </p>
        </div>
        {canManage && (
          <button type="button" className="btn btn--primary" onClick={() => setAddOpen(true)}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Designation
          </button>
        )}
      </div>

      <div className="designations-page__table-card">
        {error && <p className="designations-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="designations-page__loading">
            {Array.from({ length: 3 }).map((_, index) => (
              <div className="designations-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3.3 6.8h13.4M4.5 6.8v9a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1v-9M8 6.8V4.5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v2.3" />
            </svg>
            <p className="empty-state__title">No designations yet</p>
            <p className="empty-state__detail">
              {canManage
                ? "Add a designation to start organizing employees, e.g. Loader, Driver, Scrap Sorter."
                : "No designation has been set up yet — ask an admin to add one."}
            </p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <div className="designations-page__table-wrap">
            <table className="designations-page__table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Description</th>
                  <th>Employees</th>
                  <th>Status</th>
                  {canManage && <th className="designations-page__col-actions">Actions</th>}
                </tr>
              </thead>
              <tbody>
                {designations.map((dept) => (
                  <tr key={dept.id}>
                    <td data-label="Name">{dept.name}</td>
                    <td data-label="Description">{dept.description || "\u2014"}</td>
                    <td data-label="Employees">{dept.employee_count}</td>
                    <td data-label="Status">
                      <StatusBadge variant={dept.is_active ? "success" : "neutral"}>
                        {dept.is_active ? "Active" : "Inactive"}
                      </StatusBadge>
                    </td>
                    {canManage && (
                      <td className="designations-page__col-actions" data-label="Actions">
                        <button
                          type="button"
                          className={`btn btn--sm ${dept.is_active ? "btn--danger" : "btn--secondary"}`}
                          onClick={() => setPendingToggle(dept)}
                        >
                          {dept.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={addOpen}
        title="Add a designation"
        message={
          <div className="designations-page__form">
            <label>
              Name <span className="designations-page__required">*</span>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Loader, Driver, Scrap Sorter..."
                autoFocus
              />
            </label>
            <label>
              Description (optional)
              <input
                type="text"
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
              />
            </label>
            {addError && <p className="designations-page__field-error">{addError}</p>}
          </div>
        }
        confirmLabel={isSaving ? "Saving..." : "Add"}
        tone="primary"
        onConfirm={handleAddDesignation}
        onCancel={() => {
          setAddOpen(false);
          setAddError("");
          setForm({ name: "", description: "" });
        }}
      />

      <ConfirmDialog
        open={Boolean(pendingToggle)}
        title={pendingToggle?.is_active ? "Deactivate this designation?" : "Activate this designation?"}
        message={
          toggleError ||
          (pendingToggle?.is_active
            ? `${pendingToggle?.name} will be hidden from new-employee pickers. Existing employees keep this designation.`
            : `${pendingToggle?.name} will become available again for new employees.`)
        }
        confirmLabel={isToggling ? "Working..." : pendingToggle?.is_active ? "Deactivate" : "Activate"}
        tone={pendingToggle?.is_active ? "danger" : "primary"}
        onConfirm={handleToggleConfirm}
        onCancel={() => {
          setPendingToggle(null);
          setToggleError("");
        }}
      />
    </div>
  );
}
