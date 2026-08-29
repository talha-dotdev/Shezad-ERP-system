import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatUnitPrice, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { getSupplier } from "../../api/suppliersService.js";
import {
  approvePurchaseReturn,
  cancelPurchase,
  cancelPurchaseReturn,
  createPurchaseReturn,
  deleteSupplierBill,
  getPurchase,
  listPurchaseGoodsReceipts,
  listPurchasePayments,
  listPurchaseReturnsFor,
  listSupplierBills,
  orderPurchase,
  processPurchaseReturn,
  receivePurchase,
  recordPurchasePayment,
  uploadSupplierBill,
} from "../../api/purchasesService.js";
import "./PurchaseDetailPage.css";

const STATUS_BADGE_VARIANT = {
  DRAFT: "neutral",
  ORDERED: "warning",
  PARTIALLY_RECEIVED: "warning",
  RECEIVED: "success",
  COMPLETED: "success",
  CANCELLED: "danger",
  REQUESTED: "neutral",
  APPROVED: "warning",
  PROCESSED: "success",
  UNPAID: "danger",
  PARTIALLY_PAID: "warning",
  PAID: "success",
  OVERDUE: "danger",
};

const PAYMENT_METHODS = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "check", label: "Check" },
  { value: "online", label: "Online Payment" },
];

const RETURN_CONDITIONS = [
  { value: "GOOD", label: "Good" },
  { value: "DAMAGED", label: "Damaged" },
  { value: "DEFECTIVE", label: "Defective" },
  { value: "WRONG_ITEM", label: "Wrong Item" },
];

function statusLabel(value) {
  return value
    .toLowerCase()
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

/** Opens a new tab with a print-ready ERP invoice built from the loaded
 * purchase, and triggers the browser print dialog there — no PDF
 * library is in this project's frontend (see package.json), so
 * "print/download" is delivered via the browser's own print-to-PDF,
 * which is what "preferably PDF/download support if the existing
 * architecture allows" resolves to without introducing a new dependency. */
function printPurchaseInvoice(purchase, supplier) {
  const rows = (purchase.items || [])
    .map(
      (item) => `
      <tr>
        <td>${item.item_name}</td>
        <td>${item.quantity} ${item.unit}</td>
        <td>${formatCurrency(item.rate)}</td>
        <td>${formatCurrency(item.discount_amount)}</td>
        <td>${formatCurrency(item.tax_amount)}</td>
        <td>${formatCurrency(item.allocated_charges)}</td>
        <td>${formatUnitPrice(item.landed_unit_cost, item.unit)}</td>
        <td>${formatCurrency(item.line_total)}</td>
      </tr>`
    )
    .join("");

  const html = `
    <html>
      <head>
        <title>${purchase.purchase_number}</title>
        <style>
          body { font-family: Arial, sans-serif; color: #16233f; padding: 32px; }
          h1 { font-size: 20px; margin-bottom: 4px; }
          .muted { color: #66748c; font-size: 12.5px; }
          table { width: 100%; border-collapse: collapse; margin-top: 20px; }
          th, td { border: 1px solid #e3e8f0; padding: 8px 10px; text-align: left; font-size: 12.5px; }
          th { background: #f7f9fc; }
          .totals { margin-top: 16px; width: 280px; margin-left: auto; }
          .totals div { display: flex; justify-content: space-between; padding: 3px 0; font-size: 12.5px; }
          .totals .grand { font-weight: 700; font-size: 14px; border-top: 1px solid #e3e8f0; padding-top: 6px; margin-top: 6px; }
          .section { margin-top: 20px; }
          .sig { margin-top: 60px; display: flex; justify-content: space-between; }
          .sig div { border-top: 1px solid #16233f; width: 200px; padding-top: 4px; font-size: 11px; text-align: center; }
        </style>
      </head>
      <body>
        <h1>Purchase Invoice &mdash; ${purchase.purchase_number}</h1>
        <p class="muted">Date: ${formatDate(purchase.order_date)} | Status: ${statusLabel(purchase.status)} | Payment: ${statusLabel(purchase.payment_status)}</p>

        <div class="section">
          <strong>Supplier</strong><br/>
          ${supplier?.company_name || ""}<br/>
          ${supplier?.contact_person ? supplier.contact_person + "<br/>" : ""}
          ${supplier?.mobile_primary || ""}<br/>
          ${supplier?.full_address || ""}
        </div>

        <table>
          <thead>
            <tr><th>Item</th><th>Qty</th><th>Rate</th><th>Discount</th><th>Tax</th><th>Allocated Charges</th><th>Landed Cost</th><th>Line Total</th></tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>

        <div class="totals">
          <div><span>Subtotal</span><span>${formatCurrency(purchase.subtotal)}</span></div>
          <div><span>Discount</span><span>- ${formatCurrency(purchase.discount_amount)}</span></div>
          <div><span>Tax</span><span>+ ${formatCurrency(purchase.tax_amount)}</span></div>
          <div><span>Transport</span><span>+ ${formatCurrency(purchase.transport_charges)}</span></div>
          <div><span>Other Charges</span><span>+ ${formatCurrency(purchase.other_charges)}</span></div>
          <div class="grand"><span>Grand Total</span><span>${formatCurrency(purchase.grand_total)}</span></div>
          <div><span>Amount Paid</span><span>${formatCurrency(purchase.amount_paid)}</span></div>
          <div><span>Balance Due</span><span>${formatCurrency(purchase.balance_amount)}</span></div>
        </div>

        ${purchase.notes ? `<div class="section"><strong>Notes</strong><br/>${purchase.notes}</div>` : ""}

        <div class="sig">
          <div>Prepared By</div>
          <div>Approved By</div>
        </div>
      </body>
    </html>`;

  const printWindow = window.open("", "_blank");
  printWindow.document.write(html);
  printWindow.document.close();
  printWindow.focus();
  printWindow.print();
}

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

/** DRF's DateField rejects an empty string outright ("Date has wrong
 * format") — it only accepts a real date or the key being absent
 * entirely. Optional date fields in these modals must never be sent
 * as "" — this strips any blank ones out of the payload before it's
 * sent, regardless of how they ended up blank (cleared via the native
 * date-picker's own "clear" control, for instance). */
function withoutBlankDates(payload, dateFields) {
  const cleaned = { ...payload };
  for (const field of dateFields) {
    if (cleaned[field] === "") delete cleaned[field];
  }
  return cleaned;
}

export default function PurchaseDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const [purchase, setPurchase] = useState(null);
  const [supplier, setSupplier] = useState(null);
  const [receipts, setReceipts] = useState([]);
  const [returns, setReturns] = useState([]);
  const [payments, setPayments] = useState([]);
  const [bills, setBills] = useState([]);

  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [activeModal, setActiveModal] = useState(null); // 'receive' | 'payment' | 'return' | 'cancel'
  const [modalError, setModalError] = useState("");
  const [isSubmittingModal, setIsSubmittingModal] = useState(false);

  const [receiveLines, setReceiveLines] = useState([]);
  const [receiveNotes, setReceiveNotes] = useState("");
  const [receiveDate, setReceiveDate] = useState(todayISO());

  const [paymentForm, setPaymentForm] = useState({ amount: "", method: "cash", payment_date: todayISO(), reference: "", notes: "" });

  const [returnReason, setReturnReason] = useState("");
  const [returnDate, setReturnDate] = useState(todayISO());
  const [returnDeduction, setReturnDeduction] = useState("0");
  const [returnTransport, setReturnTransport] = useState("0");
  const [returnLines, setReturnLines] = useState([]);

  const [cancelReason, setCancelReason] = useState("");

  const [billFile, setBillFile] = useState(null);
  const [isUploadingBill, setIsUploadingBill] = useState(false);

  const canUpdate = hasPermission("purchase.update");
  const canReceive = hasPermission("purchase.receive");
  const canReturn = hasPermission("purchase.return");
  const canApproveReturn = hasPermission("purchase.return_approve");
  const canPay = hasPermission("purchase.payment");
  const canPrint = hasPermission("purchase.print");

  const load = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const purchaseData = await getPurchase(id);
      setPurchase(purchaseData);
      const [supplierData, receiptsData, returnsData, paymentsData, billsData] = await Promise.all([
        getSupplier(purchaseData.supplier).catch(() => null),
        listPurchaseGoodsReceipts(id).catch(() => []),
        listPurchaseReturnsFor(id).catch(() => []),
        listPurchasePayments(id).catch(() => []),
        listSupplierBills(id).catch(() => []),
      ]);
      setSupplier(supplierData);
      setReceipts(receiptsData);
      setReturns(returnsData);
      setPayments(paymentsData);
      setBills(Array.isArray(billsData) ? billsData : billsData.results || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this purchase."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  function closeModal() {
    setActiveModal(null);
    setModalError("");
  }

  function openReceiveModal() {
    setReceiveLines(
      (purchase.items || [])
        .filter((item) => Number(item.pending_quantity) > 0)
        .map((item) => ({
          purchase_item: item.id,
          item_name: item.item_name,
          unit: item.unit,
          pending: item.pending_quantity,
          received_quantity: "",
        }))
    );
    setReceiveNotes("");
    setReceiveDate(todayISO());
    setActiveModal("receive");
  }

  async function submitReceive() {
    const lines = receiveLines
      .filter((line) => line.received_quantity && Number(line.received_quantity) > 0)
      .map((line) => ({ purchase_item: line.purchase_item, received_quantity: line.received_quantity }));
    if (lines.length === 0) {
      setModalError("Enter a received quantity for at least one item.");
      return;
    }
    setIsSubmittingModal(true);
    setModalError("");
    try {
      await receivePurchase(id, withoutBlankDates({ lines, notes: receiveNotes, receipt_date: receiveDate }, ["receipt_date"]));
      showToast("Goods receipt recorded.");
      closeModal();
      load();
    } catch (err) {
      setModalError(getApiErrorMessage(err, "Couldn't record this receipt."));
    } finally {
      setIsSubmittingModal(false);
    }
  }

  function openPaymentModal() {
    setPaymentForm({
      amount: purchase.balance_amount != null ? String(purchase.balance_amount) : "",
      method: "cash",
      payment_date: todayISO(),
      reference: "",
      notes: "",
    });
    setActiveModal("payment");
  }

  async function submitPayment() {
    if (!paymentForm.amount || Number(paymentForm.amount) <= 0) {
      setModalError("Enter a valid payment amount.");
      return;
    }
    setIsSubmittingModal(true);
    setModalError("");
    try {
      await recordPurchasePayment(id, withoutBlankDates(paymentForm, ["payment_date"]));
      showToast("Payment recorded.");
      closeModal();
      load();
    } catch (err) {
      setModalError(getApiErrorMessage(err, "Couldn't record this payment."));
    } finally {
      setIsSubmittingModal(false);
    }
  }

  function openReturnModal() {
    setReturnReason("");
    setReturnDate(todayISO());
    setReturnDeduction("0");
    setReturnTransport("0");
    setReturnLines(
      (purchase.items || [])
        .filter((item) => Number(item.returnable_quantity) > 0)
        .map((item) => ({
          purchase_item: item.id,
          item_name: item.item_name,
          unit: item.unit,
          returnable: item.returnable_quantity,
          returned_quantity: "",
          condition: "GOOD",
        }))
    );
    setActiveModal("return");
  }

  async function submitReturn() {
    if (!returnReason.trim()) {
      setModalError("A reason is required.");
      return;
    }
    const lines = returnLines
      .filter((line) => line.returned_quantity && Number(line.returned_quantity) > 0)
      .map((line) => ({
        purchase_item: line.purchase_item,
        returned_quantity: line.returned_quantity,
        condition: line.condition,
      }));
    if (lines.length === 0) {
      setModalError("Enter a return quantity for at least one item.");
      return;
    }
    setIsSubmittingModal(true);
    setModalError("");
    try {
      await createPurchaseReturn(
        id,
        withoutBlankDates(
          {
            reason: returnReason.trim(),
            lines,
            return_date: returnDate,
            deduction_amount: returnDeduction || "0",
            transport_charges: returnTransport || "0",
          },
          ["return_date"]
        )
      );
      showToast("Purchase return created \u2014 awaiting approval.");
      closeModal();
      load();
    } catch (err) {
      setModalError(getApiErrorMessage(err, "Couldn't create this return."));
    } finally {
      setIsSubmittingModal(false);
    }
  }

  async function handleOrder() {
    try {
      await orderPurchase(id);
      showToast("Purchase marked as Ordered.");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't update this purchase."), { variant: "error" });
    }
  }

  async function submitCancel() {
    setIsSubmittingModal(true);
    setModalError("");
    try {
      await cancelPurchase(id, cancelReason.trim());
      showToast("Purchase cancelled.");
      closeModal();
      load();
    } catch (err) {
      setModalError(getApiErrorMessage(err, "Couldn't cancel this purchase."));
    } finally {
      setIsSubmittingModal(false);
    }
  }

  async function handleApproveReturn(returnId) {
    try {
      await approvePurchaseReturn(returnId);
      showToast("Return approved.");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't approve this return."), { variant: "error" });
    }
  }

  async function handleProcessReturn(returnId) {
    try {
      await processPurchaseReturn(returnId);
      showToast("Return processed \u2014 inventory and supplier balance updated.");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't process this return."), { variant: "error" });
    }
  }

  async function handleCancelReturn(returnId) {
    try {
      await cancelPurchaseReturn(returnId);
      showToast("Return cancelled.");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't cancel this return."), { variant: "error" });
    }
  }

  async function handleUploadBill(event) {
    event.preventDefault();
    if (!billFile) return;
    setIsUploadingBill(true);
    try {
      const formData = new FormData();
      formData.append("purchase", id);
      formData.append("file", billFile);
      await uploadSupplierBill(formData);
      showToast("Supplier bill uploaded.");
      setBillFile(null);
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't upload this file."), { variant: "error" });
    } finally {
      setIsUploadingBill(false);
    }
  }

  async function handleDeleteBill(billId) {
    try {
      await deleteSupplierBill(billId);
      showToast("Supplier bill removed.");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't remove this file."), { variant: "error" });
    }
  }

  if (isLoading) {
    return (
      <div className="purchase-detail-page">
        <p className="purchase-detail-page__loading">Loading purchase...</p>
      </div>
    );
  }

  if (error || !purchase) {
    return (
      <div className="purchase-detail-page">
        <p className="purchase-detail-page__error">{error || "Purchase not found."}</p>
        <Link to="/purchases" className="btn btn--secondary">
          Back to Purchases
        </Link>
      </div>
    );
  }

  const activeBill = bills.find((bill) => bill.is_active);

  return (
    <div className="purchase-detail-page">
      <div className="purchase-detail-page__header">
        <div>
          <p className="purchase-detail-page__breadcrumb">
            <Link to="/purchases">Purchases</Link> / {purchase.purchase_number}
          </p>
          <h1 className="purchase-detail-page__title">
            {purchase.purchase_number}
            <StatusBadge variant={STATUS_BADGE_VARIANT[purchase.status]}>{statusLabel(purchase.status)}</StatusBadge>
            <StatusBadge variant={STATUS_BADGE_VARIANT[purchase.payment_status]}>{statusLabel(purchase.payment_status)}</StatusBadge>
          </h1>
        </div>
        <div className="purchase-detail-page__actions">
          {canUpdate && purchase.status === "DRAFT" && (
            <button type="button" className="btn btn--secondary" onClick={() => navigate(`/purchases/${id}/edit`)}>
              Edit
            </button>
          )}
          {canUpdate && purchase.status === "DRAFT" && (
            <button type="button" className="btn btn--primary" onClick={handleOrder}>
              Mark as Ordered
            </button>
          )}
          {canReceive && ["ORDERED", "PARTIALLY_RECEIVED"].includes(purchase.status) && (
            <button type="button" className="btn btn--primary" onClick={openReceiveModal}>
              Receive
            </button>
          )}
          {canPay && purchase.status !== "CANCELLED" && Number(purchase.balance_amount) > 0 && (
            <button type="button" className="btn btn--secondary" onClick={openPaymentModal}>
              Record Payment
            </button>
          )}
          {canReturn && Number(purchase.grand_total) > 0 && ["PARTIALLY_RECEIVED", "RECEIVED", "COMPLETED"].includes(purchase.status) && (
            <button type="button" className="btn btn--secondary" onClick={openReturnModal}>
              Create Return
            </button>
          )}
          {canPrint && (
            <button type="button" className="btn btn--secondary" onClick={() => printPurchaseInvoice(purchase, supplier)}>
              Print Invoice
            </button>
          )}
          {canUpdate && !["COMPLETED", "CANCELLED"].includes(purchase.status) && (
            <button
              type="button"
              className="btn btn--danger"
              onClick={() => {
                setCancelReason("");
                setActiveModal("cancel");
              }}
            >
              Cancel
            </button>
          )}
        </div>
      </div>

      <div className="purchase-detail-page__grid">
        <section className="purchase-detail-page__card">
          <h2>Purchase Information</h2>
          <dl className="purchase-detail-page__dl">
            <div><dt>Order Date</dt><dd>{formatDate(purchase.order_date)}</dd></div>
            <div><dt>Expected Delivery</dt><dd>{purchase.expected_delivery_date ? formatDate(purchase.expected_delivery_date) : "\u2014"}</dd></div>
            <div><dt>Warehouse</dt><dd>{purchase.warehouse_name}</dd></div>
            <div><dt>Payment Method</dt><dd>{purchase.payment_method || "\u2014"}</dd></div>
            <div><dt>Payment Terms</dt><dd>{purchase.payment_terms_days} day(s)</dd></div>
            <div><dt>Due Date</dt><dd>{purchase.due_date ? formatDate(purchase.due_date) : "\u2014"}</dd></div>
            <div><dt>Created By</dt><dd>{purchase.created_by_name || "\u2014"}</dd></div>
            <div><dt>Created At</dt><dd>{formatDate(purchase.created_at)}</dd></div>
          </dl>
          {purchase.notes && (
            <>
              <h3>Notes</h3>
              <p className="purchase-detail-page__notes">{purchase.notes}</p>
            </>
          )}
          {purchase.status === "CANCELLED" && purchase.cancel_reason && (
            <>
              <h3>Cancellation Reason</h3>
              <p className="purchase-detail-page__notes">{purchase.cancel_reason}</p>
            </>
          )}
        </section>

        <section className="purchase-detail-page__card">
          <h2>Supplier Information</h2>
          {supplier ? (
            <dl className="purchase-detail-page__dl">
              <div><dt>Company</dt><dd><Link to={`/suppliers/${supplier.id}`}>{supplier.company_name}</Link></dd></div>
              <div><dt>Contact</dt><dd>{supplier.contact_person || "\u2014"}</dd></div>
              <div><dt>Phone</dt><dd>{supplier.mobile_primary}</dd></div>
              <div><dt>Payment Terms</dt><dd>{supplier.payment_terms_days} day(s)</dd></div>
              <div><dt>Current Balance</dt><dd>{formatCurrency(supplier.current_balance)}</dd></div>
              <div><dt>Credit Limit</dt><dd>{formatCurrency(supplier.credit_limit)}</dd></div>
            </dl>
          ) : (
            <p className="purchase-detail-page__notes">Supplier details unavailable.</p>
          )}
        </section>

        <section className="purchase-detail-page__card purchase-detail-page__card--wide">
          <h2>Purchased Items</h2>
          {(purchase.transport_charges > 0 || purchase.other_charges > 0) && (
            <p className="purchase-detail-page__hint">
              Transport ({formatCurrency(purchase.transport_charges)}) and other charges (
              {formatCurrency(purchase.other_charges)}) are allocated into each item's Landed
              Cost below, proportional to that item's share of the purchase's total value — this
              is the cost figure that actually flows into inventory valuation, not the raw Rate.
            </p>
          )}
          <div className="purchase-detail-page__table-wrap">
            <table className="purchase-detail-page__table">
              <thead>
                <tr>
                  <th>Item</th><th>Qty</th><th>Base Rate</th><th>Discount</th><th>Tax</th>
                  <th>Allocated Charges</th><th>Landed Unit Cost</th>
                  <th>Line Total</th><th>Received</th><th>Returned</th>
                </tr>
              </thead>
              <tbody>
                {(purchase.items || []).map((item) => (
                  <tr key={item.id}>
                    <td>{item.item_name}</td>
                    <td>{item.quantity} {item.unit}</td>
                    <td>{formatCurrency(item.rate)}</td>
                    <td>{formatCurrency(item.discount_amount)}</td>
                    <td>{formatCurrency(item.tax_amount)}</td>
                    <td>{formatCurrency(item.allocated_charges)}</td>
                    <td><strong>{formatUnitPrice(item.landed_unit_cost, item.unit)}</strong></td>
                    <td>{formatCurrency(item.line_total)}</td>
                    <td>{item.received_quantity} {item.unit}</td>
                    <td>{item.returned_quantity} {item.unit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="purchase-detail-page__card">
          <h2>Financial Summary</h2>
          <dl className="purchase-detail-page__dl">
            <div><dt>Subtotal</dt><dd>{formatCurrency(purchase.subtotal)}</dd></div>
            <div><dt>Discount</dt><dd>- {formatCurrency(purchase.discount_amount)}</dd></div>
            <div><dt>Tax</dt><dd>+ {formatCurrency(purchase.tax_amount)}</dd></div>
            <div><dt>Transport</dt><dd>+ {formatCurrency(purchase.transport_charges)}</dd></div>
            <div><dt>Other Charges</dt><dd>+ {formatCurrency(purchase.other_charges)}</dd></div>
            <div className="purchase-detail-page__dl-grand"><dt>Grand Total</dt><dd>{formatCurrency(purchase.grand_total)}</dd></div>
            <div><dt>Amount Paid</dt><dd>{formatCurrency(purchase.amount_paid)}</dd></div>
            <div><dt>Balance Due</dt><dd>{formatCurrency(purchase.balance_amount)}</dd></div>
          </dl>
        </section>

        <section className="purchase-detail-page__card">
          <h2>Payment History</h2>
          {payments.length === 0 ? (
            <p className="purchase-detail-page__empty">No payments recorded yet.</p>
          ) : (
            <ul className="purchase-detail-page__list">
              {payments.map((payment) => (
                <li key={payment.id}>
                  <strong>{formatCurrency(payment.amount)}</strong> via {payment.method} on {formatDate(payment.payment_date)}
                  {payment.reference && <span className="purchase-detail-page__muted"> \u2014 {payment.reference}</span>}
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="purchase-detail-page__card">
          <h2>Original Supplier Bill</h2>
          {activeBill ? (
            <div className="purchase-detail-page__bill">
              <a href={activeBill.file} target="_blank" rel="noreferrer" className="btn btn--secondary btn--sm">
                View / Download
              </a>
              {canUpdate && (
                <button type="button" className="btn btn--danger btn--sm" onClick={() => handleDeleteBill(activeBill.id)}>
                  Delete
                </button>
              )}
            </div>
          ) : (
            <p className="purchase-detail-page__empty">No supplier bill uploaded yet.</p>
          )}
          {canUpdate && (
            <form className="purchase-detail-page__bill-upload" onSubmit={handleUploadBill}>
              <input
                type="file"
                accept=".pdf,.jpg,.jpeg,.png"
                onChange={(event) => setBillFile(event.target.files?.[0] || null)}
              />
              <button type="submit" className="btn btn--secondary btn--sm" disabled={!billFile || isUploadingBill}>
                {activeBill ? "Replace" : "Upload"}
              </button>
            </form>
          )}
        </section>

        <section className="purchase-detail-page__card purchase-detail-page__card--wide">
          <h2>Stock / Inventory Impact (Goods Receipts)</h2>
          {receipts.length === 0 ? (
            <p className="purchase-detail-page__empty">No goods received yet.</p>
          ) : (
            <div className="purchase-detail-page__table-wrap">
              <table className="purchase-detail-page__table">
                <thead><tr><th>Receipt #</th><th>Date</th><th>Received By</th><th>Items</th></tr></thead>
                <tbody>
                  {receipts.map((receipt) => (
                    <tr key={receipt.id}>
                      <td>{receipt.receipt_number}</td>
                      <td>{formatDate(receipt.receipt_date)}</td>
                      <td>{receipt.received_by_name || "\u2014"}</td>
                      <td>
                        {(receipt.items || []).map((line) => `${line.item_name}: ${line.received_quantity}`).join(", ")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="purchase-detail-page__card purchase-detail-page__card--wide">
          <h2>Purchase Returns</h2>
          {returns.length === 0 ? (
            <p className="purchase-detail-page__empty">No returns for this purchase.</p>
          ) : (
            <div className="purchase-detail-page__table-wrap">
              <table className="purchase-detail-page__table">
                <thead><tr><th>Return #</th><th>Date</th><th>Reason</th><th>Deductions</th><th>Net Amount</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  {returns.map((ret) => (
                    <tr key={ret.id}>
                      <td>{ret.return_number}</td>
                      <td>{formatDate(ret.return_date)}</td>
                      <td>{ret.reason}</td>
                      <td>{formatCurrency((Number(ret.deduction_amount) || 0) + (Number(ret.transport_charges) || 0))}</td>
                      <td>{formatCurrency(ret.total_return_amount)}</td>
                      <td><StatusBadge variant={STATUS_BADGE_VARIANT[ret.status]}>{statusLabel(ret.status)}</StatusBadge></td>
                      <td>
                        {canApproveReturn && ret.status === "REQUESTED" && (
                          <button type="button" className="btn btn--secondary btn--sm" onClick={() => handleApproveReturn(ret.id)}>
                            Approve
                          </button>
                        )}
                        {canApproveReturn && ret.status === "APPROVED" && (
                          <button type="button" className="btn btn--primary btn--sm" onClick={() => handleProcessReturn(ret.id)}>
                            Process
                          </button>
                        )}
                        {canApproveReturn && ["REQUESTED", "APPROVED"].includes(ret.status) && (
                          <button type="button" className="btn btn--danger btn--sm" onClick={() => handleCancelReturn(ret.id)}>
                            Cancel
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {activeModal === "receive" && (
        <div className="purchase-detail-page__modal-overlay" onClick={closeModal}>
          <div className="purchase-detail-page__modal" onClick={(event) => event.stopPropagation()}>
            <h2>Receive Goods</h2>
            {modalError && <p className="purchase-detail-page__modal-error">{modalError}</p>}
            <table className="purchase-detail-page__table">
              <thead><tr><th>Item</th><th>Pending</th><th>Receive Now</th></tr></thead>
              <tbody>
                {receiveLines.map((line, index) => (
                  <tr key={line.purchase_item}>
                    <td>{line.item_name}</td>
                    <td>{line.pending} {line.unit}</td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        max={line.pending}
                        className="form-input"
                        value={line.received_quantity}
                        onChange={(event) =>
                          setReceiveLines((current) =>
                            current.map((row, rowIndex) => (rowIndex === index ? { ...row, received_quantity: event.target.value } : row))
                          )
                        }
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="form-field">
              <label className="form-field__label">Receipt Date</label>
              <input type="date" className="form-input" value={receiveDate} onChange={(event) => setReceiveDate(event.target.value)} />
            </div>
            <div className="form-field">
              <label className="form-field__label">Notes</label>
              <textarea className="form-textarea" rows={2} value={receiveNotes} onChange={(event) => setReceiveNotes(event.target.value)} />
            </div>
            <div className="purchase-detail-page__modal-actions">
              <button type="button" className="btn btn--secondary" onClick={closeModal}>Cancel</button>
              <button type="button" className="btn btn--primary" onClick={submitReceive} disabled={isSubmittingModal}>
                {isSubmittingModal ? "Saving..." : "Confirm Receipt"}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeModal === "payment" && (
        <div className="purchase-detail-page__modal-overlay" onClick={closeModal}>
          <div className="purchase-detail-page__modal" onClick={(event) => event.stopPropagation()}>
            <h2>Record Payment</h2>
            {modalError && <p className="purchase-detail-page__modal-error">{modalError}</p>}
            <p className="purchase-detail-page__muted">
              Outstanding balance: {formatCurrency(purchase.balance_amount)}
              {" "}
              <span className="purchase-detail-page__exact-amount">(exact: {purchase.balance_amount})</span>
            </p>
            <div className="form-field">
              <label className="form-field__label">Amount *</label>
              <div className="purchase-detail-page__amount-row">
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  className="form-input"
                  value={paymentForm.amount}
                  onChange={(event) => setPaymentForm((current) => ({ ...current, amount: event.target.value }))}
                />
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  onClick={() => setPaymentForm((current) => ({ ...current, amount: String(purchase.balance_amount) }))}
                >
                  Pay Full Balance
                </button>
              </div>
            </div>
            <div className="form-field">
              <label className="form-field__label">Payment Date</label>
              <input
                type="date"
                className="form-input"
                value={paymentForm.payment_date}
                onChange={(event) => setPaymentForm((current) => ({ ...current, payment_date: event.target.value }))}
              />
            </div>
            <div className="form-field">
              <label className="form-field__label">Method</label>
              <select
                className="form-select"
                value={paymentForm.method}
                onChange={(event) => setPaymentForm((current) => ({ ...current, method: event.target.value }))}
              >
                {PAYMENT_METHODS.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            </div>
            <div className="form-field">
              <label className="form-field__label">Reference</label>
              <input
                className="form-input"
                value={paymentForm.reference}
                onChange={(event) => setPaymentForm((current) => ({ ...current, reference: event.target.value }))}
              />
            </div>
            <div className="purchase-detail-page__modal-actions">
              <button type="button" className="btn btn--secondary" onClick={closeModal}>Cancel</button>
              <button type="button" className="btn btn--primary" onClick={submitPayment} disabled={isSubmittingModal}>
                {isSubmittingModal ? "Saving..." : "Record Payment"}
              </button>
            </div>
          </div>
        </div>
      )}

      {activeModal === "return" && (
        <div className="purchase-detail-page__modal-overlay" onClick={closeModal}>
          <div className="purchase-detail-page__modal" onClick={(event) => event.stopPropagation()}>
            <h2>Create Purchase Return</h2>
            {modalError && <p className="purchase-detail-page__modal-error">{modalError}</p>}
            <div className="form-field">
              <label className="form-field__label">Reason *</label>
              <textarea className="form-textarea" rows={2} value={returnReason} onChange={(event) => setReturnReason(event.target.value)} />
            </div>
            <div className="form-field">
              <label className="form-field__label">Return Date</label>
              <input type="date" className="form-input" value={returnDate} onChange={(event) => setReturnDate(event.target.value)} />
            </div>
            <div className="purchase-detail-page__deduction-row">
              <div className="form-field">
                <label className="form-field__label">Supplier Deduction</label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  className="form-input"
                  value={returnDeduction}
                  onChange={(event) => setReturnDeduction(event.target.value)}
                  placeholder="0"
                />
                <span className="purchase-detail-page__field-hint">Restocking/handling fee the supplier keeps</span>
              </div>
              <div className="form-field">
                <label className="form-field__label">Transport Charges</label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  className="form-input"
                  value={returnTransport}
                  onChange={(event) => setReturnTransport(event.target.value)}
                  placeholder="0"
                />
                <span className="purchase-detail-page__field-hint">Cost of shipping goods back</span>
              </div>
            </div>
            <table className="purchase-detail-page__table">
              <thead><tr><th>Item</th><th>Returnable</th><th>Return Qty</th><th>Condition</th></tr></thead>
              <tbody>
                {returnLines.map((line, index) => (
                  <tr key={line.purchase_item}>
                    <td>{line.item_name}</td>
                    <td>{line.returnable} {line.unit}</td>
                    <td>
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        max={line.returnable}
                        className="form-input"
                        value={line.returned_quantity}
                        onChange={(event) =>
                          setReturnLines((current) =>
                            current.map((row, rowIndex) => (rowIndex === index ? { ...row, returned_quantity: event.target.value } : row))
                          )
                        }
                      />
                    </td>
                    <td>
                      <select
                        className="form-select"
                        value={line.condition}
                        onChange={(event) =>
                          setReturnLines((current) =>
                            current.map((row, rowIndex) => (rowIndex === index ? { ...row, condition: event.target.value } : row))
                          )
                        }
                      >
                        {RETURN_CONDITIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {(() => {
              const gross = returnLines.reduce((sum, line) => {
                const purchaseItem = (purchase.items || []).find((item) => item.id === line.purchase_item);
                const rate = purchaseItem ? Number(purchaseItem.rate) : 0;
                return sum + (Number(line.returned_quantity) || 0) * rate;
              }, 0);
              const deductions = (Number(returnDeduction) || 0) + (Number(returnTransport) || 0);
              const net = gross - deductions;
              return (
                <div className="purchase-detail-page__return-summary">
                  <div><span>Gross return value</span><span>{formatCurrency(gross)}</span></div>
                  <div><span>Deductions</span><span>- {formatCurrency(deductions)}</span></div>
                  <div className="purchase-detail-page__return-summary-net"><span>Net refund/credit</span><span>{formatCurrency(net)}</span></div>
                </div>
              );
            })()}
            <div className="purchase-detail-page__modal-actions">
              <button type="button" className="btn btn--secondary" onClick={closeModal}>Cancel</button>
              <button type="button" className="btn btn--primary" onClick={submitReturn} disabled={isSubmittingModal}>
                {isSubmittingModal ? "Saving..." : "Create Return"}
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={activeModal === "cancel"}
        title="Cancel this purchase?"
        message={
          <>
            <p style={{ marginBottom: "0.6rem" }}>
              Goods already received (and any resulting payable) stay as-is \u2014 only the remaining, undelivered portion is cancelled.
            </p>
            <textarea
              className="form-textarea"
              placeholder="Reason (optional)"
              value={cancelReason}
              onChange={(event) => setCancelReason(event.target.value)}
              rows={2}
            />
            {modalError && <p className="purchase-detail-page__modal-error">{modalError}</p>}
          </>
        }
        confirmLabel={isSubmittingModal ? "Working..." : "Cancel Purchase"}
        tone="danger"
        onConfirm={submitCancel}
        onCancel={closeModal}
      />
    </div>
  );
}
