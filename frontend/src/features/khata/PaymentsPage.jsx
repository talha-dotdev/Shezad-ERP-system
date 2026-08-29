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
import { createKhataPayment, listKhataPayments } from "../../api/khataService.js";
import "./KhataShared.css";

const PAGE_SIZE = 20;

const EMPTY_FORM = {
  direction: "paid",
  account_name: "",
  amount: "",
  payment_method: "cash",
  payment_date: "",
  reference: "",
  notes: "",
};

/**
 * NOTE: this page only covers standalone "other" money movements —
 * anything with an existing owner records through that owner instead:
 * Customer/Supplier payments through Sales/Purchases, Employee payments
 * through the Employees module's own Salary/Khata (see
 * apps.khata.models.KhataPayment's docstring for why). This avoids the
 * exact duplicate-transaction problem the module brief prohibits.
 */
export default function PaymentsPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canRecord = hasPermission("khata.payment");

  const [search, setSearch] = useState("");
  const [direction, setDirection] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const fetchPayments = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listKhataPayments({
        search: search || undefined,
        direction: direction || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load payments."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, direction, page]);

  useEffect(() => {
    const timer = setTimeout(fetchPayments, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchPayments]);

  useEffect(() => {
    setPage(1);
  }, [search, direction]);

  function openModal() {
    setForm(EMPTY_FORM);
    setFormError("");
    setIsModalOpen(true);
  }

  async function handleSave() {
    setFormError("");
    if (!form.account_name.trim()) {
      setFormError("Enter an account/person name.");
      return;
    }
    if (!form.amount || Number(form.amount) <= 0) {
      setFormError("Enter an amount greater than zero.");
      return;
    }
    setIsSaving(true);
    try {
      await createKhataPayment({
        ...form,
        payment_type: "other",
        payment_date: form.payment_date || undefined,
      });
      showToast("Payment recorded.");
      setIsModalOpen(false);
      fetchPayments();
    } catch (err) {
      const fieldErrors = getApiFieldErrors(err);
      setFormError(
        fieldErrors ? Object.values(fieldErrors).flat().join(" ") : getApiErrorMessage(err, "Couldn't record this payment.")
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
          <h1 className="khata-page__title">Payments</h1>
          <p className="khata-page__subtitle">
            Standalone "other" receipts/payments only — Customer &amp; Supplier payments are recorded from their own
            Sale/Purchase pages, and Employee payments from{" "}
            <Link to="/employees/salary">Employee Salary / Khata</Link>.
          </p>
        </div>
        {canRecord && (
          <button type="button" className="btn btn--primary" onClick={openModal}>
            + Record Payment
          </button>
        )}
      </div>

      <div className="khata-page__toolbar">
        <SearchBox placeholder="Search by number, reference, name…" onChange={setSearch} />
        <select className="form-select khata-page__filter" value={direction} onChange={(event) => setDirection(event.target.value)}>
          <option value="">All Directions</option>
          <option value="received">Money Received</option>
          <option value="paid">Money Paid</option>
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
              <p className="empty-state__title">No payments found</p>
              <p className="empty-state__detail">Record a standalone "other" payment to see it here.</p>
            </div>
          ) : (
            <>
              <div className="khata-page__table-wrap">
                <table className="khata-table">
                  <thead>
                    <tr>
                      <th>Payment #</th>
                      <th>Direction</th>
                      <th>Account</th>
                      <th className="col-numeric">Amount</th>
                      <th>Method</th>
                      <th>Date</th>
                      <th>Status</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((payment) => (
                      <tr key={payment.id}>
                        <td>{payment.payment_number}</td>
                        <td>{payment.direction === "received" ? "Received" : "Paid"}</td>
                        <td>{payment.account_name || "—"}</td>
                        <td className="col-numeric">{formatCurrency(payment.amount)}</td>
                        <td>{payment.payment_method}</td>
                        <td>{formatDate(payment.payment_date)}</td>
                        <td>
                          {payment.is_cancelled ? (
                            <StatusBadge variant="danger">Cancelled</StatusBadge>
                          ) : (
                            <StatusBadge variant="success">Recorded</StatusBadge>
                          )}
                        </td>
                        <td>
                          <Link to={`/khata/receipts/khata-payment/${payment.id}`} className="btn btn--sm btn--secondary">
                            Receipt
                          </Link>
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
        title="Record Payment"
        onClose={() => setIsModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn--secondary" onClick={() => setIsModalOpen(false)}>
              Cancel
            </button>
            <button type="button" className="btn btn--primary" disabled={isSaving} onClick={handleSave}>
              {isSaving ? "Saving…" : "Save Payment"}
            </button>
          </>
        }
      >
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label">Direction</label>
            <select className="form-select" value={form.direction} onChange={(event) => setForm({ ...form, direction: event.target.value })}>
              <option value="received">Money Received</option>
              <option value="paid">Money Paid</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Account / Person Name</label>
            <input type="text" className="form-input" value={form.account_name} onChange={(event) => setForm({ ...form, account_name: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Amount</label>
            <input type="number" min="0.01" step="0.01" className="form-input" value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Payment Method</label>
            <select className="form-select" value={form.payment_method} onChange={(event) => setForm({ ...form, payment_method: event.target.value })}>
              <option value="cash">Cash</option>
              <option value="bank_transfer">Bank Transfer</option>
              <option value="cheque">Cheque</option>
              <option value="online_transfer">Online Transfer</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Date</label>
            <input type="date" className="form-input" value={form.payment_date} onChange={(event) => setForm({ ...form, payment_date: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Reference</label>
            <input type="text" className="form-input" value={form.reference} onChange={(event) => setForm({ ...form, reference: event.target.value })} />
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
