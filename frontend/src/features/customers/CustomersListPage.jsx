import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { archiveCustomer, listCustomers, restoreCustomer } from "../../api/customersService.js";
import { useToast } from "../../context/ToastContext.jsx";
import "./CustomersListPage.css";

const PAGE_SIZE = 20;

const SORT_COLUMNS = [
  { key: "customer_code", label: "Code" },
  { key: "name", label: "Name" },
  { key: "category", label: "Category" },
  { key: "city", label: "City" },
  { key: "credit_limit", label: "Credit Limit" },
  { key: "opening_balance", label: "Balance" },
  { key: "created_at", label: "Added" },
];

const NUMERIC_SORT_KEYS = new Set(["credit_limit", "opening_balance"]);

const CATEGORY_OPTIONS = [
  { value: "retail", label: "Retail" },
  { value: "wholesale", label: "Wholesale" },
  { value: "distributor", label: "Distributor" },
  { value: "contractor", label: "Contractor" },
  { value: "corporate", label: "Corporate" },
  { value: "other", label: "Other" },
];

export default function CustomersListPage() {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [customerType, setCustomerType] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("active");
  const [ordering, setOrdering] = useState("name");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [pendingArchive, setPendingArchive] = useState(null); // customer object
  const [actionError, setActionError] = useState("");

  const fetchCustomers = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listCustomers({
        search: search || undefined,
        customer_type: customerType || undefined,
        category: category || undefined,
        status,
        ordering,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load customers."));
    } finally {
      setIsLoading(false);
    }
  }, [search, customerType, category, status, ordering, page]);

  // Debounce search-as-you-type so every keystroke doesn't fire a request.
  useEffect(() => {
    const timer = setTimeout(fetchCustomers, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchCustomers]);

  useEffect(() => {
    setPage(1);
  }, [search, customerType, category, status, ordering]);

  function toggleSort(columnKey) {
    setOrdering((current) => {
      if (current === columnKey) return `-${columnKey}`;
      if (current === `-${columnKey}`) return columnKey;
      return columnKey;
    });
  }

  function sortIndicator(columnKey) {
    if (ordering === columnKey) return "\u2191";
    if (ordering === `-${columnKey}`) return "\u2193";
    return "";
  }

  async function handleConfirmArchive() {
    if (!pendingArchive) return;
    setActionError("");
    try {
      if (pendingArchive.is_deleted) {
        await restoreCustomer(pendingArchive.id);
        showToast(`${pendingArchive.name} restored.`);
      } else {
        await archiveCustomer(pendingArchive.id);
        showToast(`${pendingArchive.name} archived.`);
      }
      setPendingArchive(null);
      fetchCustomers();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    }
  }

  const customers = data.results || [];
  const hasResults = customers.length > 0;

  const activeFilterCount = useMemo(
    () => [customerType, category, status !== "active" ? status : ""].filter(Boolean).length,
    [customerType, category, status]
  );

  return (
    <div className="customers-page">
      <div className="customers-page__header">
        <div>
          <h1 className="customers-page__title">Customers</h1>
          <p className="customers-page__subtitle">
            {data.count ?? 0} {status === "archived" ? "archived" : ""} customer
            {data.count === 1 ? "" : "s"}
            {activeFilterCount > 0 ? " \u00b7 filtered" : ""}
          </p>
        </div>
        <button type="button" className="btn btn--primary" onClick={() => navigate("/customers/new")}>
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
          </svg>
          Add Customer
        </button>
      </div>

      <div className="customers-page__toolbar">
        <SearchBox placeholder="Search by name, phone, email, city..." onChange={setSearch} />

        <select
          className="form-select customers-page__filter"
          value={customerType}
          onChange={(event) => setCustomerType(event.target.value)}
          aria-label="Filter by customer type"
        >
          <option value="">All types</option>
          <option value="individual">Individual</option>
          <option value="business">Business</option>
        </select>

        <select
          className="form-select customers-page__filter"
          value={category}
          onChange={(event) => setCategory(event.target.value)}
          aria-label="Filter by category"
        >
          <option value="">All categories</option>
          {CATEGORY_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <select
          className="form-select customers-page__filter"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
          aria-label="Filter by status"
        >
          <option value="active">Active</option>
          <option value="archived">Archived</option>
          <option value="all">All</option>
        </select>
      </div>

      <div className="customers-page__table-card">
        {error && <p className="customers-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="customers-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="customers-page__skeleton-row" key={index} />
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
              {search || activeFilterCount > 0 ? "No matching customers" : "No customers yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Add your first customer to start tracking their orders and balance."}
            </p>
            {!(search || activeFilterCount > 0) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/customers/new")}>
                Add Customer
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="customers-page__table-wrap">
              <table className="customers-page__table">
                <thead>
                  <tr>
                    {SORT_COLUMNS.map((column) => (
                      <th key={column.key} className={NUMERIC_SORT_KEYS.has(column.key) ? "col-numeric" : undefined}>
                        <button type="button" className="customers-page__sort-btn" onClick={() => toggleSort(column.key)}>
                          {column.label}
                          <span className="customers-page__sort-icon">{sortIndicator(column.key)}</span>
                        </button>
                      </th>
                    ))}
                    <th>Type</th>
                    <th>Phone</th>
                    <th>Status</th>
                    <th className="customers-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {customers.map((customer) => {
                    const initials = customer.name
                      ? customer.name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase()
                      : "?";
                    return (
                    <tr key={customer.id}>
                      <td data-label="Code">{customer.customer_code}</td>
                      <td data-label="Name">
                        <Link to={`/customers/${customer.id}`} className="customers-page__identity">
                          <span className="customers-page__avatar" aria-hidden="true">{initials}</span>
                          <span className="customers-page__identity-text">
                            <span className="customers-page__name-link">{customer.name}</span>
                            {customer.company_name && (
                              <span className="customers-page__identity-sub">{customer.company_name}</span>
                            )}
                          </span>
                        </Link>
                      </td>
                      <td data-label="Category" className="customers-page__capitalize">{customer.category}</td>
                      <td data-label="City">{customer.city || "\u2014"}</td>
                      <td data-label="Credit Limit" className="col-numeric">{formatCurrency(customer.credit_limit)}</td>
                      <td data-label="Balance" className="col-numeric">{formatCurrency(customer.current_balance)}</td>
                      <td data-label="Added">{formatDate(customer.created_at)}</td>
                      <td data-label="Type" className="customers-page__capitalize">{customer.customer_type}</td>
                      <td data-label="Phone">{customer.phone}</td>
                      <td data-label="Status">
                        {customer.is_deleted ? (
                          <StatusBadge variant="neutral">Archived</StatusBadge>
                        ) : customer.is_active ? (
                          <StatusBadge variant="success">Active</StatusBadge>
                        ) : (
                          <StatusBadge variant="warning">Inactive</StatusBadge>
                        )}
                      </td>
                      <td className="customers-page__col-actions" data-label="Actions">
                        <div className="customers-page__row-actions">
                          <Link to={`/customers/${customer.id}/edit`} className="btn btn--secondary btn--sm">
                            Edit
                          </Link>
                          <button
                            type="button"
                            className="btn btn--danger btn--sm"
                            onClick={() => setPendingArchive(customer)}
                          >
                            {customer.is_deleted ? "Restore" : "Archive"}
                          </button>
                        </div>
                      </td>
                    </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(pendingArchive)}
        title={pendingArchive?.is_deleted ? "Restore this customer?" : "Archive this customer?"}
        message={
          actionError ||
          (pendingArchive?.is_deleted
            ? `${pendingArchive?.name} will reappear in the active customers list.`
            : `${pendingArchive?.name} will be hidden from the active list. You can restore them anytime from the Archived filter.`)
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
