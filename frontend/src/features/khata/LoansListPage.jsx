import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import KhataTabs from "./KhataTabs.jsx";
import Modal from "../../components/common/Modal.jsx";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { createLoan, getLoanDashboard, listLoans } from "../../api/khataService.js";
import "./KhataShared.css";

const PAGE_SIZE = 20;

const STATUS_VARIANT = {
  active: "success",
  partially_repaid: "warning",
  fully_repaid: "neutral",
  overdue: "danger",
  cancelled: "neutral",
};

function statusLabel(value) {
  return value
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

const EMPTY_FORM = {
  direction: "lend",
  counterparty_name: "",
  counterparty_type: "individual",
  counterparty_phone: "",
  principal_amount: "",
  loan_date: "",
  due_date: "",
  interest_type: "none",
  interest_value: "",
  purpose: "",
  reference: "",
  notes: "",
};

export default function LoansListPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canCreate = hasPermission("khata.loan.create");

  const [search, setSearch] = useState("");
  const [direction, setDirection] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [summary, setSummary] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const fetchLoans = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listLoans({
        search: search || undefined,
        direction: direction || undefined,
        status: status || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load loans."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, direction, status, page]);

  useEffect(() => {
    const timer = setTimeout(fetchLoans, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchLoans]);

  useEffect(() => {
    setPage(1);
  }, [search, direction, status]);

  useEffect(() => {
    getLoanDashboard()
      .then(setSummary)
      .catch(() => setSummary(null));
  }, [data]);

  function openModal() {
    setForm(EMPTY_FORM);
    setFormError("");
    setIsModalOpen(true);
  }

  async function handleSave() {
    setFormError("");
    if (!form.counterparty_name.trim()) {
      setFormError("Borrower/lender name is required.");
      return;
    }
    if (!form.principal_amount || Number(form.principal_amount) <= 0) {
      setFormError("Enter an amount greater than zero.");
      return;
    }
    setIsSaving(true);
    try {
      await createLoan({
        ...form,
        loan_date: form.loan_date || undefined,
        due_date: form.due_date || undefined,
        interest_value: form.interest_type === "none" ? undefined : form.interest_value || "0",
      });
      showToast("Loan recorded.");
      setIsModalOpen(false);
      fetchLoans();
    } catch (err) {
      const fieldErrors = getApiFieldErrors(err);
      setFormError(
        fieldErrors ? Object.values(fieldErrors).flat().join(" ") : getApiErrorMessage(err, "Couldn't create this loan.")
      );
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="khata-page">
      <KhataTabs />

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">Loans</h1>
          <p className="khata-page__subtitle">Money lent to others and money borrowed — always separate from Sales/Purchases</p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={openModal}>
            + New Loan
          </button>
        )}
      </div>

      {summary && (
        <div className="khata-page__summary-strip">
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Loan Receivable</span>
            <span className="khata-page__summary-value">{formatCurrency(summary.total_loan_receivable)}</span>
          </div>
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Loan Payable</span>
            <span className="khata-page__summary-value">{formatCurrency(summary.total_loan_payable)}</span>
          </div>
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Active Loans</span>
            <span className="khata-page__summary-value">{summary.active_loans}</span>
          </div>
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Overdue Loans</span>
            <span className="khata-page__summary-value">{summary.overdue_loans}</span>
          </div>
        </div>
      )}

      <div className="khata-page__toolbar">
        <SearchBox placeholder="Search by name, loan number…" onChange={setSearch} />
        <select className="form-select khata-page__filter" value={direction} onChange={(event) => setDirection(event.target.value)}>
          <option value="">All Directions</option>
          <option value="lend">Money We Lent</option>
          <option value="borrow">Money We Borrowed</option>
        </select>
        <select className="form-select khata-page__filter" value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All Statuses</option>
          <option value="active">Active</option>
          <option value="partially_repaid">Partially Repaid</option>
          <option value="fully_repaid">Fully Repaid</option>
          <option value="overdue">Overdue</option>
          <option value="cancelled">Cancelled</option>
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
              <p className="empty-state__title">No loans found</p>
              <p className="empty-state__detail">Record a loan to track money lent or borrowed.</p>
            </div>
          ) : (
            <>
              <div className="khata-page__table-wrap">
                <table className="khata-table">
                  <thead>
                    <tr>
                      <th>Loan #</th>
                      <th>Counterparty</th>
                      <th>Direction</th>
                      <th className="col-numeric">Principal</th>
                      <th className="col-numeric">Repaid</th>
                      <th className="col-numeric">Outstanding</th>
                      <th>Date</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((loan) => (
                      <tr key={loan.id}>
                        <td><Link to={`/khata/loans/${loan.id}`}>{loan.loan_number}</Link></td>
                        <td>{loan.counterparty_name}</td>
                        <td>{loan.direction === "lend" ? "Money Lent" : "Money Borrowed"}</td>
                        <td className="col-numeric">{formatCurrency(loan.principal_amount)}</td>
                        <td className="col-numeric">{formatCurrency(loan.total_repaid)}</td>
                        <td className="col-numeric">{formatCurrency(loan.outstanding_amount)}</td>
                        <td>{formatDate(loan.loan_date)}</td>
                        <td><StatusBadge variant={STATUS_VARIANT[loan.status] || "neutral"}>{statusLabel(loan.status)}</StatusBadge></td>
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
        title="New Loan"
        onClose={() => setIsModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn--secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </button>
            <button type="button" className="btn btn--primary" disabled={isSaving} onClick={handleSave}>
              {isSaving ? "Saving…" : "Save Loan"}
            </button>
          </>
        }
        width="680px"
      >
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label">Direction</label>
            <select className="form-select" value={form.direction} onChange={(event) => setForm({ ...form, direction: event.target.value })}>
              <option value="lend">We are lending money</option>
              <option value="borrow">We are borrowing money</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Counterparty Type</label>
            <select className="form-select" value={form.counterparty_type} onChange={(event) => setForm({ ...form, counterparty_type: event.target.value })}>
              <option value="individual">Individual</option>
              <option value="business">Business</option>
            </select>
          </div>
          <div className="form-field form-field--span-2">
            <label className="form-field__label">Counterparty Name</label>
            <input type="text" className="form-input" value={form.counterparty_name} onChange={(event) => setForm({ ...form, counterparty_name: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Phone</label>
            <input type="text" className="form-input" value={form.counterparty_phone} onChange={(event) => setForm({ ...form, counterparty_phone: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Amount</label>
            <input type="number" min="0.01" step="0.01" className="form-input" value={form.principal_amount} onChange={(event) => setForm({ ...form, principal_amount: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Loan Date</label>
            <input type="date" className="form-input" value={form.loan_date} onChange={(event) => setForm({ ...form, loan_date: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Due Date (optional)</label>
            <input type="date" className="form-input" value={form.due_date} onChange={(event) => setForm({ ...form, due_date: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Interest</label>
            <select className="form-select" value={form.interest_type} onChange={(event) => setForm({ ...form, interest_type: event.target.value })}>
              <option value="none">No Interest</option>
              <option value="fixed">Fixed Amount</option>
              <option value="percentage">Simple Percentage</option>
            </select>
          </div>
          {form.interest_type !== "none" && (
            <div className="form-field">
              <label className="form-field__label">{form.interest_type === "fixed" ? "Interest Amount" : "Interest %"}</label>
              <input type="number" min="0" step="0.01" className="form-input" value={form.interest_value} onChange={(event) => setForm({ ...form, interest_value: event.target.value })} />
            </div>
          )}
          <div className="form-field form-field--span-2">
            <label className="form-field__label">Purpose</label>
            <input type="text" className="form-input" value={form.purpose} onChange={(event) => setForm({ ...form, purpose: event.target.value })} />
          </div>
          <div className="form-field form-field--span-2">
            <label className="form-field__label">Notes</label>
            <textarea className="form-textarea" value={form.notes} onChange={(event) => setForm({ ...form, notes: event.target.value })} />
          </div>
        </div>
        {formError && <p className="form-field__error" style={{ marginTop: 10 }}>{formError}</p>}
      </Modal>
    </div>
  );
}
