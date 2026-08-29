import { useCallback, useEffect, useState, useRef } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import DetailSkeleton from "../../components/common/DetailSkeleton.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import {
  archiveSupplier,
  blockSupplier,
  deleteSupplierDocument,
  getSupplier,
  restoreSupplier,
  unblockSupplier,
  uploadSupplierDocument,
  verifySupplierDocument,
} from "../../api/suppliersService.js";
import "./SupplierDetailPage.css";

const DOCUMENT_TYPE_OPTIONS = [
  { value: "contract", label: "Contract" },
  { value: "tax_certificate", label: "Tax Certificate" },
  { value: "cnic_copy", label: "CNIC Copy" },
  { value: "business_license", label: "Business License" },
  { value: "bank_documents", label: "Bank Documents" },
  { value: "other", label: "Other" },
];

const PAYMENT_METHOD_LABELS = {
  cash: "Cash",
  bank_transfer: "Bank Transfer",
  check: "Check",
  online: "Online Payment",
};

const TOAST_SUCCESS_MESSAGE = {
  archive: (name) => `${name} was archived.`,
  restore: (name) => `${name} was restored.`,
  block: (name) => `${name} was blocked.`,
  unblock: (name) => `${name} was unblocked.`,
};

export default function SupplierDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const fileInputRef = useRef(null);

  const canUpdate = hasPermission("supplier.update");
  const canDelete = hasPermission("supplier.delete");
  const canBlock = hasPermission("supplier.block");
  const canViewFinancials = hasPermission("supplier.modify_financials");
  const canVerifyDocuments = hasPermission("supplier.verify_document");

  const [supplier, setSupplier] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  // pendingAction: 'archive' | 'restore' | 'block' | 'unblock'
  const [pendingAction, setPendingAction] = useState(null);
  const [blockReason, setBlockReason] = useState("");
  const [actionError, setActionError] = useState("");

  const [uploadType, setUploadType] = useState("contract");
  const [uploadError, setUploadError] = useState("");
  const [isUploading, setIsUploading] = useState(false);

  const loadSupplier = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const data = await getSupplier(id);
      setSupplier(data);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this supplier."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadSupplier();
  }, [loadSupplier]);

  async function handleConfirmAction() {
    if (!pendingAction) return;
    setActionError("");

    // Same backend requirement as SuppliersListPage: blocking a supplier
    // always needs a non-empty reason (audit trail). Checked here before
    // calling the API so the error is immediate and accurate instead of
    // a generic 400 after the fact.
    if (pendingAction === "block" && !blockReason.trim()) {
      setActionError("A reason is required to block a supplier.");
      return;
    }

    try {
      if (pendingAction === "archive") {
        await archiveSupplier(id);
        setPendingAction(null);
        showToast(TOAST_SUCCESS_MESSAGE.archive(supplier.company_name));
        navigate("/suppliers");
        return;
      }
      if (pendingAction === "restore") await restoreSupplier(id);
      if (pendingAction === "block") await blockSupplier(id, blockReason.trim());
      if (pendingAction === "unblock") await unblockSupplier(id);
      setPendingAction(null);
      setBlockReason("");
      showToast(TOAST_SUCCESS_MESSAGE[pendingAction](supplier.company_name));
      loadSupplier();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    }
  }

  async function handleFileSelected(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadError("");
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("supplier", id);
      formData.append("document_type", uploadType);
      formData.append("file", file);
      await uploadSupplierDocument(formData);
      showToast("Document uploaded.");
      loadSupplier();
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't upload this document.");
      setUploadError(message);
      showToast(message, { variant: "error" });
    } finally {
      setIsUploading(false);
    }
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleVerifyDocument(documentId) {
    setUploadError("");
    try {
      await verifySupplierDocument(documentId);
      showToast("Document verified.");
      loadSupplier();
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't verify this document.");
      setUploadError(message);
      showToast(message, { variant: "error" });
    }
  }

  async function handleDeleteDocument(documentId) {
    setUploadError("");
    try {
      await deleteSupplierDocument(documentId);
      showToast("Document removed.");
      loadSupplier();
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't remove this document.");
      setUploadError(message);
      showToast(message, { variant: "error" });
    }
  }

  if (isLoading) {
    return (
      <div className="supplier-detail-page">
        <DetailSkeleton />
      </div>
    );
  }

  if (error || !supplier) {
    // "Supplier not found" vs a generic error — getApiErrorMessage already
    // reads the backend's 404 message, so this covers both cases without
    // guessing at status codes here.
    return (
      <div className="supplier-detail-page">
        <p className="supplier-detail-page__breadcrumb">
          <Link to="/suppliers">Suppliers</Link>
        </p>
        <div className="supplier-detail-page__error">{error || "Supplier not found."}</div>
      </div>
    );
  }

  function statusBadge() {
    if (supplier.status === "blocked") return <StatusBadge variant="danger">Blocked</StatusBadge>;
    if (supplier.status === "inactive") return <StatusBadge variant="warning">Inactive</StatusBadge>;
    return <StatusBadge variant="success">Active</StatusBadge>;
  }

  function dialogCopy() {
    switch (pendingAction) {
      case "archive":
        return {
          title: "Archive this supplier?",
          message: `${supplier.company_name} will be hidden from the active list. You can restore them anytime.`,
          confirmLabel: "Archive",
          tone: "danger",
        };
      case "restore":
        return {
          title: "Restore this supplier?",
          message: `${supplier.company_name} will reappear in the active suppliers list.`,
          confirmLabel: "Restore",
          tone: "primary",
        };
      case "block":
        return {
          title: "Block this supplier?",
          message: `${supplier.company_name} will not be usable on new purchase orders until unblocked.`,
          confirmLabel: "Block",
          tone: "danger",
        };
      case "unblock":
        return {
          title: "Unblock this supplier?",
          message: `${supplier.company_name} will be reactivated and usable on new purchase orders again.`,
          confirmLabel: "Unblock",
          tone: "primary",
        };
      default:
        return {};
    }
  }

  const dialog = dialogCopy();
  const documents = supplier.documents || [];

  return (
    <div className="supplier-detail-page">
      <p className="supplier-detail-page__breadcrumb">
        <Link to="/suppliers">Suppliers</Link> / {supplier.company_name}
      </p>

      <div className="supplier-detail-page__header">
        <div className="supplier-detail-page__identity">
          <span className="supplier-detail-page__avatar" aria-hidden="true">
            {supplier.company_name?.slice(0, 1).toUpperCase()}
          </span>
          <div>
            <div className="supplier-detail-page__name-row">
              <h1 className="supplier-detail-page__name">{supplier.company_name}</h1>
              <span className="supplier-detail-page__code">{supplier.supplier_code}</span>
            </div>
            {supplier.contact_person && (
              <p className="supplier-detail-page__contact">{supplier.contact_person}</p>
            )}
            <div className="supplier-detail-page__badges">
              {supplier.is_deleted && <StatusBadge variant="neutral">Archived</StatusBadge>}
              <StatusBadge variant="accent">{supplier.business_type_display || supplier.business_type}</StatusBadge>
              {supplier.category_name && <StatusBadge variant="neutral">{supplier.category_name}</StatusBadge>}
              {!supplier.is_deleted && statusBadge()}
            </div>
          </div>
        </div>

        <div className="supplier-detail-page__actions">
          {/* Same fix as SuppliersListPage: Edit/Block only apply to an
              active-or-inactive supplier, not an archived one. */}
          {canUpdate && !supplier.is_deleted && (
            <Link to={`/suppliers/${id}/edit`} className="btn btn--secondary">
              Edit
            </Link>
          )}
          {canBlock && !supplier.is_deleted && supplier.status !== "blocked" && (
            <button type="button" className="btn btn--warning" onClick={() => setPendingAction("block")}>
              Block
            </button>
          )}
          {canBlock && !supplier.is_deleted && supplier.status === "blocked" && (
            <button type="button" className="btn btn--secondary" onClick={() => setPendingAction("unblock")}>
              Unblock
            </button>
          )}
          {canDelete && (
            <button
              type="button"
              className={`btn ${supplier.is_deleted ? "btn--secondary" : "btn--danger"}`}
              onClick={() => setPendingAction(supplier.is_deleted ? "restore" : "archive")}
            >
              {supplier.is_deleted ? "Restore" : "Archive"}
            </button>
          )}
        </div>
      </div>

      {supplier.status === "blocked" && supplier.blocked_reason && (
        <div className="supplier-detail-page__blocked-banner">
          <strong>Blocked{supplier.blocked_by_name ? ` by ${supplier.blocked_by_name}` : ""}</strong>
          {supplier.blocked_at ? ` on ${formatDate(supplier.blocked_at)}` : ""}: {supplier.blocked_reason}
        </div>
      )}

      <div className="supplier-detail-page__grid">
        <section className="supplier-detail-page__card">
          <h2 className="supplier-detail-page__card-title">Supplier Information</h2>
          <dl className="supplier-detail-page__facts">
            <div>
              <dt>Mobile</dt>
              <dd>{supplier.mobile_primary}</dd>
            </div>
            <div>
              <dt>WhatsApp</dt>
              <dd>{supplier.mobile_whatsapp || "\u2014"}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{supplier.email || "\u2014"}</dd>
            </div>
            <div>
              <dt>NTN</dt>
              <dd>{supplier.ntn_number || "\u2014"}</dd>
            </div>
            <div>
              <dt>CNIC</dt>
              <dd>{supplier.cnic || "\u2014"}</dd>
            </div>
            <div>
              <dt>License No.</dt>
              <dd>{supplier.license_number || "\u2014"}</dd>
            </div>
            <div>
              <dt>City</dt>
              <dd>{supplier.city || "\u2014"}</dd>
            </div>
            <div>
              <dt>Province</dt>
              <dd>{supplier.province || "\u2014"}</dd>
            </div>
            <div>
              <dt>Country</dt>
              <dd>{supplier.country || "\u2014"}</dd>
            </div>
            <div className="supplier-detail-page__fact--wide">
              <dt>Full Address</dt>
              <dd>{supplier.full_address || "\u2014"}</dd>
            </div>
            <div className="supplier-detail-page__fact--wide">
              <dt>Pickup Location</dt>
              <dd>{supplier.pickup_location || "\u2014"}</dd>
            </div>
          </dl>
        </section>

        <section className="supplier-detail-page__card">
          <h2 className="supplier-detail-page__card-title">Operational Details</h2>
          <dl className="supplier-detail-page__facts">
            <div>
              <dt>Rating</dt>
              <dd>{supplier.rating ? `${supplier.rating} / 5` : "\u2014"}</dd>
            </div>
            <div>
              <dt>Preferred Material Grade</dt>
              <dd>{supplier.preferred_material_grade || "\u2014"}</dd>
            </div>
            <div>
              <dt>Contract Type</dt>
              <dd>{supplier.contract_type_display || "\u2014"}</dd>
            </div>
            <div>
              <dt>Transport Charges</dt>
              <dd>{supplier.transport_charge_policy_display || "\u2014"}</dd>
            </div>
            <div>
              <dt>Default Transporter</dt>
              <dd>{supplier.default_transporter || "\u2014"}</dd>
            </div>
            <div>
              <dt>Vehicle Number</dt>
              <dd>{supplier.vehicle_number || "\u2014"}</dd>
            </div>
            <div>
              <dt>Weighbridge Preference</dt>
              <dd>{supplier.weighbridge_preference_display || "\u2014"}</dd>
            </div>
            <div>
              <dt>Avg. Moisture Deduction</dt>
              <dd>{supplier.avg_moisture_deduction ?? "0"}%</dd>
            </div>
            {supplier.quality_notes && (
              <div className="supplier-detail-page__fact--wide">
                <dt>Quality Notes</dt>
                <dd className="supplier-detail-page__notes">{supplier.quality_notes}</dd>
              </div>
            )}
          </dl>
        </section>

        {canViewFinancials ? (
          <section className="supplier-detail-page__card">
            <h2 className="supplier-detail-page__card-title">Financial Information</h2>
            <dl className="supplier-detail-page__facts">
              <div>
                <dt>Current Balance</dt>
                <dd className="supplier-detail-page__amount">{formatCurrency(supplier.current_balance)}</dd>
              </div>
              <div>
                <dt>Credit Limit</dt>
                <dd className="supplier-detail-page__amount">{formatCurrency(supplier.credit_limit)}</dd>
              </div>
              <div>
                <dt>Opening Balance</dt>
                <dd className="supplier-detail-page__amount">{formatCurrency(supplier.opening_balance)}</dd>
              </div>
              <div>
                <dt>Total Purchases</dt>
                <dd className="supplier-detail-page__amount">{formatCurrency(supplier.total_purchases)}</dd>
              </div>
              <div>
                <dt>Payment Terms</dt>
                <dd>
                  {supplier.payment_terms_days === 0
                    ? "Immediate"
                    : `Net-${supplier.payment_terms_days} days`}
                </dd>
              </div>
              <div>
                <dt>Preferred Payment Method</dt>
                <dd>{PAYMENT_METHOD_LABELS[supplier.preferred_payment_method] || "\u2014"}</dd>
              </div>
              <div>
                <dt>Bank Name</dt>
                <dd>{supplier.bank_name || "\u2014"}</dd>
              </div>
              <div>
                <dt>Bank Account No.</dt>
                <dd>{supplier.bank_account_no || "\u2014"}</dd>
              </div>
              <div>
                <dt>IBAN</dt>
                <dd>{supplier.iban || "\u2014"}</dd>
              </div>
              <div>
                <dt>Tax Rate</dt>
                <dd>{supplier.tax_rate ?? "0"}%</dd>
              </div>
            </dl>
          </section>
        ) : (
          <section className="supplier-detail-page__card">
            <h2 className="supplier-detail-page__card-title">Financial Information</h2>
            <p className="supplier-detail-page__restricted">
              Your role doesn't include <code>supplier.modify_financials</code> — balances and bank details
              are hidden.
            </p>
          </section>
        )}

        <section className="supplier-detail-page__card">
          <h2 className="supplier-detail-page__card-title">Record</h2>
          <dl className="supplier-detail-page__facts">
            <div>
              <dt>Added By</dt>
              <dd>{supplier.created_by_name || "\u2014"}</dd>
            </div>
            <div>
              <dt>Added On</dt>
              <dd>{formatDate(supplier.created_at)}</dd>
            </div>
            <div>
              <dt>Last Updated</dt>
              <dd>{formatDate(supplier.updated_at)}</dd>
            </div>
          </dl>
        </section>

        {(supplier.internal_notes || supplier.remarks) && (
          <section className="supplier-detail-page__card supplier-detail-page__card--wide">
            <h2 className="supplier-detail-page__card-title">Notes</h2>
            {supplier.internal_notes && (
              <p className="supplier-detail-page__notes">
                <strong>Internal:</strong> {supplier.internal_notes}
              </p>
            )}
            {supplier.remarks && <p className="supplier-detail-page__notes">{supplier.remarks}</p>}
          </section>
        )}

        <section className="supplier-detail-page__card supplier-detail-page__card--wide">
          <div className="supplier-detail-page__docs-header">
            <h2 className="supplier-detail-page__card-title">Documents</h2>
            {canUpdate && (
              <div className="supplier-detail-page__upload">
                <select
                  className="form-select"
                  value={uploadType}
                  onChange={(event) => setUploadType(event.target.value)}
                  disabled={isUploading}
                >
                  {DOCUMENT_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isUploading}
                >
                  {isUploading ? "Uploading..." : "Upload Document"}
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  hidden
                  onChange={handleFileSelected}
                  accept=".pdf,.jpg,.jpeg,.png,.doc,.docx"
                />
              </div>
            )}
          </div>

          {uploadError && <p className="supplier-detail-page__upload-error">{uploadError}</p>}

          {documents.length === 0 ? (
            <p className="supplier-detail-page__no-docs">No documents uploaded yet.</p>
          ) : (
            <div className="supplier-detail-page__docs-table-wrap">
              <table className="supplier-detail-page__docs-table">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Size</th>
                    <th>Uploaded</th>
                    <th>Expiry</th>
                    <th>Verification</th>
                    <th className="supplier-detail-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((doc) => (
                    <tr key={doc.id}>
                      <td data-label="Type">{doc.document_type_display}</td>
                      <td data-label="Size">{doc.file_size || "\u2014"}</td>
                      <td data-label="Uploaded">{formatDate(doc.created_at)}</td>
                      <td data-label="Expiry">
                        {doc.expiry_date ? (
                          <span className={doc.is_expired ? "supplier-detail-page__expired" : ""}>
                            {formatDate(doc.expiry_date)}
                            {doc.is_expired ? " (expired)" : ""}
                          </span>
                        ) : (
                          "\u2014"
                        )}
                      </td>
                      <td data-label="Verification">
                        {doc.verified_at ? (
                          <StatusBadge variant="success">Verified</StatusBadge>
                        ) : (
                          <StatusBadge variant="warning">Pending</StatusBadge>
                        )}
                      </td>
                      <td className="supplier-detail-page__col-actions" data-label="Actions">
                        <div className="supplier-detail-page__doc-actions">
                          <a
                            href={doc.file}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="btn btn--secondary btn--sm"
                          >
                            View
                          </a>
                          {canVerifyDocuments && !doc.verified_at && (
                            <button
                              type="button"
                              className="btn btn--secondary btn--sm"
                              onClick={() => handleVerifyDocument(doc.id)}
                            >
                              Verify
                            </button>
                          )}
                          {canUpdate && (
                            <button
                              type="button"
                              className="btn btn--danger btn--sm"
                              onClick={() => handleDeleteDocument(doc.id)}
                            >
                              Delete
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={dialog.title}
        message={
          pendingAction === "block" ? (
            <>
              <p style={{ marginBottom: "0.6rem" }}>{dialog.message}</p>
              <textarea
                className="form-textarea"
                placeholder="Reason for blocking (required)"
                value={blockReason}
                onChange={(event) => setBlockReason(event.target.value)}
                rows={3}
                autoFocus
              />
              {actionError && <p className="supplier-detail-page__dialog-error">{actionError}</p>}
            </>
          ) : (
            actionError || dialog.message
          )
        }
        confirmLabel={dialog.confirmLabel}
        tone={dialog.tone}
        onConfirm={handleConfirmAction}
        onCancel={() => {
          setPendingAction(null);
          setBlockReason("");
          setActionError("");
        }}
      />
    </div>
  );
}
