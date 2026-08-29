import { useCallback, useEffect, useState } from "react";
import KhataTabs from "./KhataTabs.jsx";
import Modal from "../../components/common/Modal.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { listCustomers } from "../../api/customersService.js";
import { listSuppliers } from "../../api/suppliersService.js";
import { listLoans } from "../../api/khataService.js";
import { createAdjustment, listAdjustments, reverseAdjustment } from "../../api/khataService.js";
import "./KhataShared.css";

const PAGE_SIZE = 20;

const PARTY_TYPE_LABELS = { customer: "Customer", supplier: "Supplier", loan: "Loan" };

const EMPTY_FORM = {
  party_type: "customer",
  party_id: "",
  adjustment_type: "correction",
  amount: "",
  adjustment_date: "",
  reason: "",
  reference: "",
  notes: "",
};

export default function AdjustmentsPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canAdjust = hasPermission("khata.adjust");

  const [partyTypeFilter, setPartyTypeFilter] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [partyOptions, setPartyOptions] = useState([]);
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [reversingId, setReversingId] = useState(null);
  const [reverseReason, setReverseReason] = useState("");

  const fetchAdjustments = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listAdjustments({
        party_type: partyTypeFilter || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load adjustments."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [partyTypeFilter, page]);

  useEffect(() => {
    fetchAdjustments();
  }, [fetchAdjustments]);

  useEffect(() => {
    setPage(1);
  }, [partyTypeFilter]);

  useEffect(() => {
    if (!isModalOpen) return;
    const loaders = {
      customer: () => listCustomers({ page_size: 200, ordering: "name" }).then((r) => r.results.map((c) => ({ id: c.id, label: c.name }))),
      supplier: () => listSuppliers({ page_size: 200, ordering: "company_name" }).then((r) => r.results.map((s) => ({ id: s.id, label: s.company_name }))),
      loan: () => listLoans({ page_size: 200 }).then((r) => r.results.map((l) => ({ id: l.id, label: `${l.loan_number} — ${l.counterparty_name}` }))),
    };
    loaders[form.party_type]().then(setPartyOptions).catch(() => setPartyOptions([]));
  }, [isModalOpen, form.party_type]);

  function openModal() {
    setForm(EMPTY_FORM);
    setFormError("");
    setIsModalOpen(true);
  }

  async function handleSave() {
    setFormError("");
    if (!form.party_id) {
      setFormError("Select an account.");
      return;
    }
    if (!form.amount || Number(form.amount) <= 0) {
      setFormError("Enter an amount greater than zero.");
      return;
    }
    if (!form.reason.trim()) {
      setFormError("A reason is required.");
      return;
    }
    setIsSaving(true);
    try {
      await createAdjustment({ ...form, adjustment_date: form.adjustment_date || undefined });
      showToast("Adjustment recorded.");
      setIsModalOpen(false);
      fetchAdjustments();
    } catch (err) {
      const fieldErrors = getApiFieldErrors(err);
      setFormError(
        fieldErrors ? Object.values(fieldErrors).flat().join(" ") : getApiErrorMessage(err, "Couldn't create this adjustment.")
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function handleReverse() {
    try {
      await reverseAdjustment(reversingId, reverseReason);
      showToast("Adjustment reversed.");
      setReversingId(null);
      setReverseReason("");
      fetchAdjustments();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't reverse this adjustment."), { variant: "error" });
    }
  }

  return (
    <div className="khata-page">
      <KhataTabs />

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">Adjustments</h1>
          <p className="khata-page__subtitle">
            Opening balances, corrections, and credit/debit adjustments — never a silent edit or delete
          </p>
        </div>
        {canAdjust && (
          <button type="button" className="btn btn--primary" onClick={openModal}>
            + New Adjustment
          </button>
        )}
      </div>

      <div className="khata-page__toolbar">
        <select className="form-select khata-page__filter" value={partyTypeFilter} onChange={(event) => setPartyTypeFilter(event.target.value)}>
          <option value="">All Account Types</option>
          <option value="customer">Customer</option>
          <option value="supplier">Supplier</option>
          <option value="loan">Loan</option>
        </select>
      </div>

      {error && <p className="khata-page__error">{error}</p>}

      {isLoading && (
        <div className="khata-page__loading">
          {Array.from({ length: 5 }).map((_, index) => (
            <div className="khata-page__skeleton-row" key={index} />
          ))}
        </div>
      )}

      {!isLoading && !error && (
        <div className="khata-page__card">
          {data.results.length === 0 ? (
            <div className="empty-state">
              <p className="empty-state__title">No adjustments found</p>
              <p className="empty-state__detail">Create an adjustment to record an opening balance or correction.</p>
            </div>
          ) : (
            <>
              <div className="khata-page__table-wrap">
                <table className="khata-table">
                  <thead>
                    <tr>
                      <th>Adjustment #</th>
                      <th>Account</th>
                      <th>Type</th>
                      <th className="col-numeric">Amount</th>
                      <th>Date</th>
                      <th>Reason</th>
                      <th>Status</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((adjustment) => (
                      <tr key={adjustment.id}>
                        <td>{adjustment.adjustment_number}</td>
                        <td>{adjustment.party_display_name} <span style={{ color: "var(--text-secondary)" }}>({PARTY_TYPE_LABELS[adjustment.party_type]})</span></td>
                        <td>{adjustment.adjustment_type.replace("_", " ")}</td>
                        <td className="col-numeric">{formatCurrency(adjustment.amount)}</td>
                        <td>{formatDate(adjustment.adjustment_date)}</td>
                        <td className="khata-table__wrap">{adjustment.reason}</td>
                        <td>
                          {adjustment.is_reversed ? (
                            <StatusBadge variant="neutral">Reversed</StatusBadge>
                          ) : (
                            <StatusBadge variant="success">Posted</StatusBadge>
                          )}
                        </td>
                        <td>
                          {canAdjust && !adjustment.is_reversed && (
                            <button type="button" className="btn btn--sm btn--secondary" onClick={() => setReversingId(adjustment.id)}>
                              Reverse
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination page={page} pageSize={PAGE_SIZE} count={data.count} onPageChange={setPage} />
            </>
          )}
        </div>
      )}

      <Modal
        open={isModalOpen}
        title="New Adjustment"
        onClose={() => setIsModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn--secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </button>
            <button type="button" className="btn btn--primary" disabled={isSaving} onClick={handleSave}>
              {isSaving ? "Saving…" : "Save Adjustment"}
            </button>
          </>
        }
      >
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label">Account Type</label>
            <select className="form-select" value={form.party_type} onChange={(event) => setForm({ ...form, party_type: event.target.value, party_id: "" })}>
              <option value="customer">Customer</option>
              <option value="supplier">Supplier</option>
              <option value="loan">Loan</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Account</label>
            <select className="form-select" value={form.party_id} onChange={(event) => setForm({ ...form, party_id: event.target.value })}>
              <option value="">Select…</option>
              {partyOptions.map((option) => (
                <option key={option.id} value={option.id}>{option.label}</option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Adjustment Type</label>
            <select className="form-select" value={form.adjustment_type} onChange={(event) => setForm({ ...form, adjustment_type: event.target.value })}>
              <option value="opening_balance">Opening Balance</option>
              <option value="correction">Correction</option>
              <option value="credit_adjustment">Credit Adjustment</option>
              <option value="debit_adjustment">Debit Adjustment</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Amount</label>
            <input type="number" min="0.01" step="0.01" className="form-input" value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Date</label>
            <input type="date" className="form-input" value={form.adjustment_date} onChange={(event) => setForm({ ...form, adjustment_date: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Reference</label>
            <input type="text" className="form-input" value={form.reference} onChange={(event) => setForm({ ...form, reference: event.target.value })} />
          </div>
          <div className="form-field form-field--span-2">
            <label className="form-field__label">Reason</label>
            <textarea className="form-textarea" value={form.reason} onChange={(event) => setForm({ ...form, reason: event.target.value })} />
          </div>
        </div>
        {formError && <p className="form-field__error" style={{ marginTop: 10 }}>{formError}</p>}
      </Modal>

      <Modal
        open={!!reversingId}
        title="Reverse Adjustment"
        onClose={() => setReversingId(null)}
        footer={
          <>
            <button type="button" className="btn btn--secondary" onClick={() => setReversingId(null)}>
              Cancel
            </button>
            <button type="button" className="btn btn--danger" onClick={handleReverse}>
              Reverse
            </button>
          </>
        }
      >
        <p>This creates a new, opposite adjustment referencing the original — the original entry is never deleted.</p>
        <div className="form-field">
          <label className="form-field__label">Reason for reversal</label>
          <textarea className="form-textarea" value={reverseReason} onChange={(event) => setReverseReason(event.target.value)} />
        </div>
      </Modal>
    </div>
  );
}
