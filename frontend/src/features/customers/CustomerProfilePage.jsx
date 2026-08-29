import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import DetailSkeleton from "../../components/common/DetailSkeleton.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { archiveCustomer, getCustomer, restoreCustomer } from "../../api/customersService.js";
import { useToast } from "../../context/ToastContext.jsx";
import "./CustomerProfilePage.css";

const PAYMENT_TERMS_LABELS = {
  cash: "Cash",
  due_on_receipt: "Due on Receipt",
  net_7: "7 Days",
  net_15: "15 Days",
  net_30: "30 Days",
  net_60: "60 Days",
};

export default function CustomerProfilePage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [customer, setCustomer] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [showConfirm, setShowConfirm] = useState(false);
  const [actionError, setActionError] = useState("");

  const loadCustomer = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const data = await getCustomer(id);
      setCustomer(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this customer."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadCustomer();
  }, [loadCustomer]);

  async function handleConfirmToggle() {
    setActionError("");
    try {
      if (customer.is_deleted) {
        const updated = await restoreCustomer(id);
        setCustomer(updated);
        showToast(`${updated.name} restored.`);
      } else {
        await archiveCustomer(id);
        await loadCustomer();
        showToast(`${customer.name} archived.`);
      }
      setShowConfirm(false);
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    }
  }

  if (isLoading) {
    return (
      <div className="customer-profile-page">
        <DetailSkeleton />
      </div>
    );
  }

  if (error || !customer) {
    return (
      <div className="customer-profile-page">
        <p className="customer-profile-page__breadcrumb">
          <Link to="/customers">Customers</Link>
        </p>
        <div className="customer-profile-page__error">{error || "Customer not found."}</div>
      </div>
    );
  }

  return (
    <div className="customer-profile-page">
      <p className="customer-profile-page__breadcrumb">
        <Link to="/customers">Customers</Link> / {customer.name}
      </p>

      <div className="customer-profile-page__header">
        <div className="customer-profile-page__identity">
          <span className="customer-profile-page__avatar" aria-hidden="true">
            {customer.name.slice(0, 1).toUpperCase()}
          </span>
          <div>
            <div className="customer-profile-page__name-row">
              <h1 className="customer-profile-page__name">{customer.name}</h1>
              <span className="customer-profile-page__code">{customer.customer_code}</span>
            </div>
            {customer.company_name && (
              <p className="customer-profile-page__company">{customer.company_name}</p>
            )}
            <div className="customer-profile-page__badges">
              <StatusBadge variant="accent">{customer.customer_type}</StatusBadge>
              <StatusBadge variant="neutral">{customer.category}</StatusBadge>
              {customer.is_deleted ? (
                <StatusBadge variant="neutral">Archived</StatusBadge>
              ) : customer.is_active ? (
                <StatusBadge variant="success">Active</StatusBadge>
              ) : (
                <StatusBadge variant="warning">Inactive</StatusBadge>
              )}
            </div>
          </div>
        </div>

        <div className="customer-profile-page__actions">
          <Link to={`/customers/${id}/edit`} className="btn btn--secondary">
            Edit
          </Link>
          <button type="button" className="btn btn--danger" onClick={() => setShowConfirm(true)}>
            {customer.is_deleted ? "Restore" : "Archive"}
          </button>
        </div>
      </div>

      <div className="customer-profile-page__grid">
        <section className="customer-profile-page__card">
          <h2 className="dashboard-section__title">Contact Details</h2>
          <dl className="customer-profile-page__facts">
            <div>
              <dt>Phone</dt>
              <dd>{customer.phone}</dd>
            </div>
            <div>
              <dt>Alternate Phone</dt>
              <dd>{customer.alternate_phone || "\u2014"}</dd>
            </div>
            <div>
              <dt>WhatsApp</dt>
              <dd>{customer.whatsapp || "\u2014"}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{customer.email || "\u2014"}</dd>
            </div>
            <div>
              <dt>City</dt>
              <dd>{customer.city || "\u2014"}</dd>
            </div>
            <div>
              <dt>Province</dt>
              <dd>{customer.province || "\u2014"}</dd>
            </div>
            <div>
              <dt>Postal Code</dt>
              <dd>{customer.postal_code || "\u2014"}</dd>
            </div>
            <div className="customer-profile-page__fact--wide">
              <dt>Address</dt>
              <dd>{customer.address || "\u2014"}</dd>
            </div>
            <div>
              <dt>CNIC</dt>
              <dd>{customer.cnic || "\u2014"}</dd>
            </div>
            <div>
              <dt>NTN</dt>
              <dd>{customer.ntn || "\u2014"}</dd>
            </div>
          </dl>
        </section>

        <section className="customer-profile-page__card">
          <h2 className="dashboard-section__title">Financial Summary</h2>
          <dl className="customer-profile-page__facts">
            <div>
              <dt>Opening Balance</dt>
              <dd className="customer-profile-page__amount">{formatCurrency(customer.opening_balance)}</dd>
            </div>
            <div>
              <dt>Total Sales</dt>
              <dd>No sales yet</dd>
            </div>
            <div>
              <dt>Total Payments</dt>
              <dd>No payments yet</dd>
            </div>
            <div>
              <dt>Current Balance</dt>
              <dd className="customer-profile-page__amount">{formatCurrency(customer.current_balance)}</dd>
            </div>
            <div>
              <dt>Credit Limit</dt>
              <dd className="customer-profile-page__amount">{formatCurrency(customer.credit_limit)}</dd>
            </div>
            <div>
              <dt>Available Credit</dt>
              <dd className="customer-profile-page__amount">{formatCurrency(customer.available_credit)}</dd>
            </div>
          </dl>
        </section>

        <section className="customer-profile-page__card">
          <h2 className="dashboard-section__title">Account</h2>
          <dl className="customer-profile-page__facts">
            <div>
              <dt>Payment Terms</dt>
              <dd>{PAYMENT_TERMS_LABELS[customer.payment_terms] || customer.payment_terms}</dd>
            </div>
            <div>
              <dt>Balance Type</dt>
              <dd className="customer-profile-page__capitalize">{customer.opening_balance_type}</dd>
            </div>
            <div>
              <dt>Added By</dt>
              <dd>{customer.created_by?.full_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Added On</dt>
              <dd>{formatDate(customer.created_at)}</dd>
            </div>
            <div>
              <dt>Last Updated</dt>
              <dd>{formatDate(customer.updated_at)}</dd>
            </div>
          </dl>
        </section>

        {customer.notes && (
          <section className="customer-profile-page__card customer-profile-page__card--wide">
            <h2 className="dashboard-section__title">Notes</h2>
            <p className="customer-profile-page__notes">{customer.notes}</p>
          </section>
        )}
      </div>

      <ConfirmDialog
        open={showConfirm}
        title={customer.is_deleted ? "Restore this customer?" : "Archive this customer?"}
        message={
          actionError ||
          (customer.is_deleted
            ? `${customer.name} will reappear in the active customers list.`
            : `${customer.name} will be hidden from the active list. You can restore them anytime.`)
        }
        confirmLabel={customer.is_deleted ? "Restore" : "Archive"}
        tone={customer.is_deleted ? "primary" : "danger"}
        onConfirm={handleConfirmToggle}
        onCancel={() => {
          setShowConfirm(false);
          setActionError("");
        }}
      />
    </div>
  );
}
