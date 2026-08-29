import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import DeliveryDialog from "./components/DeliveryDialog.jsx";
import ReturnDialog from "./components/ReturnDialog.jsx";
import PaymentDialog from "./components/PaymentDialog.jsx";
import ProcessReturnDialog from "./components/ProcessReturnDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { listWarehouses } from "../../api/coreService.js";
import {
  approveSalesReturn,
  cancelSalesOrder,
  cancelSalesPayment,
  cancelSalesReturn,
  confirmSalesOrder,
  createSalesDelivery,
  getSalesOrder,
  listSalesDeliveries,
  listSalesPayments,
  listSalesReturns,
  processSalesReturn,
  recordSalesPayment,
  requestSalesReturn,
  uploadSalesDocument,
} from "../../api/salesService.js";
import "./SalesOrderDetailPage.css";

// Pre-handover fix (Problem 3) — must match the key registered in
// apps/accounts/sensitive_actions.py exactly.
const BELOW_COST_SALE_ACTION = "sale.confirm_below_cost";

/** Builds the OwnerVerificationDialog's human-readable label from the
 * backend's own below_cost_items breakdown (see confirmSalesOrder's
 * docstring) — the frontend never recomputes which items are below cost
 * or by how much itself, it just reads what the 403 already told it. */
function belowCostLabel(details) {
  const items = details?.below_cost_items || [];
  if (items.length === 0) return "confirm this sale, which is priced below inventory average cost";
  const summary = items
    .map((i) => `${i.item_name} at ${formatCurrency(i.selling_price)} (cost ${formatCurrency(i.average_cost)})`)
    .join(", ");
  return `confirm this sale — it's priced below average cost for: ${summary}`;
}

const STATUS_VARIANT = {
  draft: "neutral",
  confirmed: "primary",
  partially_delivered: "warning",
  delivered: "success",
  completed: "success",
  cancelled: "danger",
};

const PAYMENT_STATUS_VARIANT = {
  unpaid: "danger",
  partially_paid: "warning",
  paid: "success",
  overdue: "danger",
  returned: "accent",
};

function statusLabel(value) {
  return (value || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function SalesOrderDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const canUpdate = hasPermission("sale.update");
  const canConfirm = hasPermission("sale.confirm");
  const canCancel = hasPermission("sale.cancel");
  const canDeliver = hasPermission("sale.deliver");
  const canReturn = hasPermission("sale.return");
  const canPay = hasPermission("sale.payment");

  const [order, setOrder] = useState(null);
  const [deliveries, setDeliveries] = useState([]);
  const [returns, setReturns] = useState([]);
  const [payments, setPayments] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [pendingAction, setPendingAction] = useState(null); // 'confirm' | 'cancel'
  const [cancelReason, setCancelReason] = useState("");
  const [actionError, setActionError] = useState("");
  const [isActing, setIsActing] = useState(false);

  const [openDialog, setOpenDialog] = useState(null); // 'delivery' | 'return' | 'payment' | null
  const [dialogError, setDialogError] = useState("");
  const [isSubmittingDialog, setIsSubmittingDialog] = useState(false);

  const [pendingReturnAction, setPendingReturnAction] = useState(null); // { returnId, action: 'approve'|'cancel' }
  const [returnActionError, setReturnActionError] = useState("");
  const [processingReturn, setProcessingReturn] = useState(null); // the return object being processed, or null
  const [processError, setProcessError] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [pendingPaymentCancel, setPendingPaymentCancel] = useState(null); // paymentId
  const [paymentCancelReason, setPaymentCancelReason] = useState("");
  const ownerVerification = useOwnerVerifiedAction();

  const fetchOrder = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getSalesOrder(id);
      setOrder(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this sale."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  const fetchSubResources = useCallback(async () => {
    try {
      const [deliveriesResult, returnsResult, paymentsResult] = await Promise.all([
        listSalesDeliveries(id),
        listSalesReturns(id),
        listSalesPayments(id),
      ]);
      setDeliveries(deliveriesResult?.results || []);
      setReturns(returnsResult?.results || []);
      setPayments(paymentsResult?.results || []);
    } catch (err) {
      console.error("Couldn't load delivery/return/payment history:", err);
    }
  }, [id]);

  useEffect(() => {
    fetchOrder();
    fetchSubResources();
  }, [fetchOrder, fetchSubResources]);

  useEffect(() => {
    (async () => {
      try {
        const result = await listWarehouses({ page_size: 100 });
        setWarehouses(result?.results || []);
      } catch (err) {
        console.error("Couldn't load warehouses:", err);
      }
    })();
  }, []);

  async function handleDeliverySubmit(payload) {
    setIsSubmittingDialog(true);
    setDialogError("");
    try {
      await createSalesDelivery({ sale: id, ...payload });
      showToast("Delivery recorded.");
      setOpenDialog(null);
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record this delivery."));
    } finally {
      setIsSubmittingDialog(false);
    }
  }

  async function handleReturnSubmit(payload) {
    setIsSubmittingDialog(true);
    setDialogError("");
    try {
      await requestSalesReturn({ sale: id, ...payload });
      showToast("Return requested.");
      setOpenDialog(null);
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't request this return."));
    } finally {
      setIsSubmittingDialog(false);
    }
  }

  async function handlePaymentSubmit(payload) {
    setIsSubmittingDialog(true);
    setDialogError("");
    try {
      await recordSalesPayment({ sale: id, ...payload });
      showToast("Payment recorded.");
      setOpenDialog(null);
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record this payment."));
    } finally {
      setIsSubmittingDialog(false);
    }
  }

  async function handleReturnAction() {
    if (!pendingReturnAction) return;
    setReturnActionError("");
    setIsActing(true);
    try {
      const { returnId, action } = pendingReturnAction;
      if (action === "approve") {
        await approveSalesReturn(returnId);
        showToast("Return approved.");
      } else if (action === "cancel") {
        await cancelSalesReturn(returnId, "");
        showToast("Return cancelled.");
      }
      setPendingReturnAction(null);
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      setReturnActionError(getApiErrorMessage(err, "That action couldn't be completed."));
    } finally {
      setIsActing(false);
    }
  }

  async function handleProcessReturn({ billPhoto, ...payload }) {
    if (!processingReturn) return;
    setIsProcessing(true);
    setProcessError("");
    try {
      await processSalesReturn(processingReturn.id, payload);
      if (billPhoto) {
        try {
          await uploadSalesDocument(id, billPhoto, "return_proof", "", processingReturn.id);
        } catch (uploadErr) {
          // The return itself already processed successfully — a failed
          // photo upload shouldn't look like the whole action failed,
          // just surface it separately (Problem 2's photo is a deterrent,
          // never a blocker).
          showToast(getApiErrorMessage(uploadErr, "Return processed, but the bill photo failed to upload."), {
            variant: "error",
          });
        }
      }
      showToast("Return processed — stock updated.");
      setProcessingReturn(null);
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      setProcessError(getApiErrorMessage(err, "Couldn't process this return."));
    } finally {
      setIsProcessing(false);
    }
  }

  async function handlePaymentCancel() {
    if (!pendingPaymentCancel) return;
    setIsActing(true);
    try {
      await cancelSalesPayment(pendingPaymentCancel, paymentCancelReason.trim());
      showToast("Payment cancelled.");
      setPendingPaymentCancel(null);
      setPaymentCancelReason("");
      fetchOrder();
      fetchSubResources();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't cancel this payment."), { variant: "error" });
    } finally {
      setIsActing(false);
    }
  }

  async function handleConfirmAction() {
    setActionError("");
    if (pendingAction === "cancel" && !cancelReason.trim()) {
      setActionError("A reason is required to cancel a sale.");
      return;
    }
    setIsActing(true);
    try {
      if (pendingAction === "confirm") {
        // Pre-handover fix (Problem 3) — confirmSalesOrder may come back
        // with an owner_verification_required 403 if any line is priced
        // below the item's current inventory average cost;
        // useOwnerVerifiedAction shows OwnerVerificationDialog (built
        // from the details the backend itself sends back — see
        // belowCostLabel above) and transparently retries with the
        // verification token once confirmed. A normal, at-or-above-cost
        // sale never even sees this — it just succeeds immediately.
        await ownerVerification.run(
          BELOW_COST_SALE_ACTION,
          null,
          belowCostLabel,
          (config) => confirmSalesOrder(id, config)
        );
        showToast("Sale confirmed.");
      } else if (pendingAction === "cancel") {
        await cancelSalesOrder(id, cancelReason.trim());
        showToast("Sale cancelled.");
      }
      setPendingAction(null);
      setCancelReason("");
      fetchOrder();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    } finally {
      setIsActing(false);
    }
  }

  if (isLoading) {
    return (
      <div className="sales-order-detail-page">
        <p>Loading...</p>
      </div>
    );
  }

  if (error || !order) {
    return (
      <div className="sales-order-detail-page">
        <p className="sales-order-detail-page__error">{error || "Sale not found."}</p>
        <Link to="/sales/orders" className="btn btn--secondary">
          Back to Sales
        </Link>
      </div>
    );
  }

  const isDraft = order.status === "draft";
  const canBeCancelled = order.status !== "cancelled" && order.status !== "completed";

  const dialogCopy =
    pendingAction === "confirm"
      ? {
          title: "Confirm this sale?",
          message:
            "The customer's credit limit will be checked and this sale will move to Confirmed, ready for delivery.",
          confirmLabel: "Confirm Sale",
          tone: "primary",
        }
      : pendingAction === "cancel"
      ? { title: "Cancel this sale?", confirmLabel: "Cancel Sale", tone: "danger" }
      : {};

  return (
    <div className="sales-order-detail-page">
      <div className="sales-order-detail-page__header">
        <div>
          <div className="sales-order-detail-page__title-row">
            <h1 className="sales-order-detail-page__title">{order.sale_number}</h1>
            <StatusBadge variant={STATUS_VARIANT[order.status] || "neutral"}>
              {statusLabel(order.status)}
            </StatusBadge>
            <StatusBadge variant={PAYMENT_STATUS_VARIANT[order.payment_status] || "neutral"}>
              {statusLabel(order.payment_status)}
            </StatusBadge>
            {order.has_returns && order.payment_status !== "returned" && (
              <StatusBadge variant="danger">Returned</StatusBadge>
            )}
          </div>
          <p className="sales-order-detail-page__subtitle">
            {order.customer_name} \u00b7 {formatDate(order.sale_date)} \u00b7 {order.warehouse_name}
          </p>
        </div>
        <div className="sales-order-detail-page__actions">
          <Link to={`/sales/orders/${id}/invoice`} className="btn btn--secondary">
            View Invoice
          </Link>
          {isDraft && canUpdate && (
            <Link to={`/sales/orders/${id}/edit`} className="btn btn--secondary">
              Edit
            </Link>
          )}
          {isDraft && canConfirm && (
            <button type="button" className="btn btn--primary" onClick={() => setPendingAction("confirm")}>
              Confirm Sale
            </button>
          )}
          {!isDraft && order.status !== "cancelled" && canDeliver && (
            <button type="button" className="btn btn--secondary" onClick={() => { setDialogError(""); setOpenDialog("delivery"); }}>
              Record Delivery
            </button>
          )}
          {!isDraft && order.status !== "cancelled" && canReturn && (
            <button type="button" className="btn btn--secondary" onClick={() => { setDialogError(""); setOpenDialog("return"); }}>
              Request Return
            </button>
          )}
          {!isDraft && order.status !== "cancelled" && canPay && order.amount_due > 0 && (
            <button type="button" className="btn btn--secondary" onClick={() => { setDialogError(""); setOpenDialog("payment"); }}>
              Record Payment
            </button>
          )}
          {canBeCancelled && canCancel && (
            <button type="button" className="btn btn--danger" onClick={() => setPendingAction("cancel")}>
              Cancel Sale
            </button>
          )}
        </div>
      </div>

      <div className="sales-order-detail-page__grid">
        <div className="sales-order-detail-page__card">
          <h2 className="sales-order-detail-page__card-title">Customer</h2>
          {order.customer ? (
            <dl className="sales-order-detail-page__dl">
              <div>
                <dt>Name</dt>
                <dd>{order.customer.name}</dd>
              </div>
              <div>
                <dt>Code</dt>
                <dd>{order.customer.customer_code}</dd>
              </div>
              <div>
                <dt>Phone</dt>
                <dd>{order.customer.phone}</dd>
              </div>
            </dl>
          ) : (
            <dl className="sales-order-detail-page__dl">
              <div>
                <dt>Type</dt>
                <dd>
                  <StatusBadge variant="neutral">Walk-in</StatusBadge>
                </dd>
              </div>
              <div>
                <dt>Name</dt>
                <dd>{order.walk_in_customer_name || "\u2014"}</dd>
              </div>
              {order.walk_in_customer_phone && (
                <div>
                  <dt>Phone</dt>
                  <dd>{order.walk_in_customer_phone}</dd>
                </div>
              )}
            </dl>
          )}
        </div>

        <div className="sales-order-detail-page__card">
          <h2 className="sales-order-detail-page__card-title">Sale Info</h2>
          <dl className="sales-order-detail-page__dl">
            <div>
              <dt>Warehouse</dt>
              <dd>{order.warehouse_name}</dd>
            </div>
            <div>
              <dt>Payment Terms</dt>
              <dd>{statusLabel(order.payment_terms)}</dd>
            </div>
            <div>
              <dt>Due Date</dt>
              <dd>{order.due_date ? formatDate(order.due_date) : "\u2014"}</dd>
            </div>
            <div>
              <dt>Created By</dt>
              <dd>{order.created_by?.full_name || "\u2014"}</dd>
            </div>
          </dl>
        </div>

        <div className="sales-order-detail-page__card">
          <h2 className="sales-order-detail-page__card-title">Balance</h2>
          <dl className="sales-order-detail-page__dl">
            <div>
              <dt>Grand Total</dt>
              <dd>{formatCurrency(order.grand_total)}</dd>
            </div>
            <div>
              <dt>Amount Paid</dt>
              <dd>{formatCurrency(order.amount_paid)}</dd>
            </div>
            <div>
              <dt>Amount Due</dt>
              <dd className="sales-order-detail-page__due">{formatCurrency(order.amount_due)}</dd>
            </div>
          </dl>
        </div>
      </div>

      <div className="sales-order-detail-page__card">
        <h2 className="sales-order-detail-page__card-title">Items</h2>
        <div className="sales-order-detail-page__table-wrap">
          <table className="sales-order-detail-page__table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Qty</th>
                <th>Rate</th>
                <th>Discount</th>
                <th>Tax</th>
                <th>Line Total</th>
                <th>Delivered</th>
                <th>Returned</th>
              </tr>
            </thead>
            <tbody>
              {order.items.map((line) => (
                <tr key={line.id}>
                  <td>{line.item?.name}</td>
                  <td>
                    {line.quantity_ordered} {line.unit}
                  </td>
                  <td>{formatCurrency(line.rate)}</td>
                  <td>{formatCurrency(line.discount)}</td>
                  <td>{formatCurrency(line.tax)}</td>
                  <td>{formatCurrency(line.line_total)}</td>
                  <td>{line.delivered_quantity}</td>
                  <td>{line.returned_quantity}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="sales-order-detail-page__totals">
          <span>Subtotal: {formatCurrency(order.subtotal)}</span>
          <span>Discount: -{formatCurrency(order.discount)}</span>
          <span>Tax: {formatCurrency(order.tax)}</span>
          <span>Transport: {formatCurrency(order.transport_charges)}</span>
          <span>Other: {formatCurrency(order.other_charges)}</span>
          <strong>Grand Total: {formatCurrency(order.grand_total)}</strong>
        </div>
      </div>

      {order.notes && (
        <div className="sales-order-detail-page__card">
          <h2 className="sales-order-detail-page__card-title">Notes</h2>
          <p className="sales-order-detail-page__notes">{order.notes}</p>
        </div>
      )}

      <div className="sales-order-detail-page__card">
        <h2 className="sales-order-detail-page__card-title">Deliveries</h2>
        {deliveries.length === 0 ? (
          <p className="sales-order-detail-page__empty">No deliveries recorded yet.</p>
        ) : (
          <div className="sales-order-detail-page__table-wrap">
            <table className="sales-order-detail-page__table">
              <thead>
                <tr>
                  <th>Delivery #</th>
                  <th>Date</th>
                  <th>Warehouse</th>
                  <th>Items</th>
                  <th>Delivered By</th>
                </tr>
              </thead>
              <tbody>
                {deliveries.map((delivery) => (
                  <tr key={delivery.id}>
                    <td>{delivery.delivery_number}</td>
                    <td>{formatDate(delivery.delivery_date)}</td>
                    <td>{delivery.warehouse_name}</td>
                    <td>
                      {(delivery.delivery_items || [])
                        .map((di) => `${di.item_name} x${di.quantity_delivered}`)
                        .join(", ")}
                    </td>
                    <td>{delivery.delivered_by?.full_name || "\u2014"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="sales-order-detail-page__card">
        <h2 className="sales-order-detail-page__card-title">Returns</h2>
        {returns.length === 0 ? (
          <p className="sales-order-detail-page__empty">No returns yet.</p>
        ) : (
          <div className="sales-order-detail-page__table-wrap">
            <table className="sales-order-detail-page__table">
              <thead>
                <tr>
                  <th>Return #</th>
                  <th>Date</th>
                  <th>Items</th>
                  <th>Refunded</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {returns.map((ret) => (
                  <tr key={ret.id}>
                    <td>{ret.return_number}</td>
                    <td>{formatDate(ret.return_date)}</td>
                    <td>{(ret.items || []).map((li) => `${li.item?.name} x${li.quantity_returned}`).join(", ")}</td>
                    <td>
                      {ret.status === "processed" ? (
                        <>
                          {formatCurrency(ret.refund_amount)}
                          {Number(ret.deduction_amount) > 0 && (
                            <span className="sales-order-detail-page__deduction-note">
                              {" "}
                              ({formatCurrency(ret.deduction_amount)} kept)
                            </span>
                          )}
                        </>
                      ) : (
                        "\u2014"
                      )}
                    </td>
                    <td>
                      <StatusBadge variant={STATUS_VARIANT[ret.status] || "neutral"}>
                        {statusLabel(ret.status)}
                      </StatusBadge>
                    </td>
                    <td className="sales-order-detail-page__row-actions">
                      {ret.status === "requested" && canReturn && (
                        <button
                          type="button"
                          className="btn btn--secondary btn--sm"
                          onClick={() => { setReturnActionError(""); setPendingReturnAction({ returnId: ret.id, action: "approve" }); }}
                        >
                          Approve
                        </button>
                      )}
                      {ret.status === "approved" && canReturn && (
                        <button
                          type="button"
                          className="btn btn--primary btn--sm"
                          onClick={() => { setProcessError(""); setProcessingReturn(ret); }}
                        >
                          Process
                        </button>
                      )}
                      {(ret.status === "requested" || ret.status === "approved") && canReturn && (
                        <button
                          type="button"
                          className="btn btn--danger btn--sm"
                          onClick={() => { setReturnActionError(""); setPendingReturnAction({ returnId: ret.id, action: "cancel" }); }}
                        >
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
      </div>

      <div className="sales-order-detail-page__card">
        <h2 className="sales-order-detail-page__card-title">Payments</h2>
        {payments.length === 0 ? (
          <p className="sales-order-detail-page__empty">No payments recorded yet.</p>
        ) : (
          <div className="sales-order-detail-page__table-wrap">
            <table className="sales-order-detail-page__table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Method</th>
                  <th>Reference</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {payments.map((payment) => (
                  <tr key={payment.id} className={payment.is_cancelled ? "sales-order-detail-page__row--cancelled" : ""}>
                    <td>{formatDate(payment.payment_date)}</td>
                    <td>{payment.is_refund ? `-${formatCurrency(payment.amount)}` : formatCurrency(payment.amount)}</td>
                    <td>{statusLabel(payment.payment_method)}</td>
                    <td>{payment.reference_number || "\u2014"}</td>
                    <td>
                      {payment.is_refund && <StatusBadge variant="warning">Refund</StatusBadge>}{" "}
                      <StatusBadge variant={payment.is_cancelled ? "danger" : "success"}>
                        {payment.is_cancelled ? "Cancelled" : "Recorded"}
                      </StatusBadge>
                    </td>
                    <td>
                      {!payment.is_cancelled && canPay && (
                        <button
                          type="button"
                          className="btn btn--danger btn--sm"
                          onClick={() => { setPaymentCancelReason(""); setPendingPaymentCancel(payment.id); }}
                        >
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
      </div>

      <DeliveryDialog
        open={openDialog === "delivery"}
        saleItems={order.items}
        warehouses={warehouses}
        defaultWarehouseId={order.warehouse}
        onSubmit={handleDeliverySubmit}
        onClose={() => setOpenDialog(null)}
        isSubmitting={isSubmittingDialog}
        error={dialogError}
      />
      <ReturnDialog
        open={openDialog === "return"}
        saleItems={order.items}
        onSubmit={handleReturnSubmit}
        onClose={() => setOpenDialog(null)}
        isSubmitting={isSubmittingDialog}
        error={dialogError}
      />
      <PaymentDialog
        open={openDialog === "payment"}
        amountDue={order.amount_due}
        onSubmit={handlePaymentSubmit}
        onClose={() => setOpenDialog(null)}
        isSubmitting={isSubmittingDialog}
        error={dialogError}
      />

      <ProcessReturnDialog
        open={Boolean(processingReturn)}
        fullValue={
          processingReturn
            ? (processingReturn.items || []).reduce(
                (sum, line) => sum + Number(line.quantity_returned || 0) * Number(line.rate || 0),
                0
              )
            : 0
        }
        warehouses={warehouses}
        defaultWarehouseId={order.warehouse}
        maxRefundable={order.amount_paid}
        onSubmit={handleProcessReturn}
        onClose={() => setProcessingReturn(null)}
        isSubmitting={isProcessing}
        error={processError}
      />

      <ConfirmDialog
        open={Boolean(pendingReturnAction)}
        title={pendingReturnAction?.action === "approve" ? "Approve this return?" : "Cancel this return request?"}
        message={
          returnActionError ||
          (pendingReturnAction?.action === "approve"
            ? "Stock is not affected yet — that happens only when the return is Processed."
            : "This return request will be marked Cancelled.")
        }
        confirmLabel={isActing ? "Working..." : pendingReturnAction?.action === "approve" ? "Approve" : "Cancel Return"}
        tone={pendingReturnAction?.action === "cancel" ? "danger" : "primary"}
        onConfirm={handleReturnAction}
        onCancel={() => {
          setPendingReturnAction(null);
          setReturnActionError("");
        }}
      />

      <ConfirmDialog
        open={Boolean(pendingPaymentCancel)}
        title="Cancel this payment?"
        message={
          <>
            <p style={{ marginBottom: "0.6rem" }}>
              This reverses the payment against the sale's balance without deleting the record.
            </p>
            <textarea
              className="form-textarea"
              placeholder="Reason (optional)"
              value={paymentCancelReason}
              onChange={(event) => setPaymentCancelReason(event.target.value)}
              rows={2}
            />
          </>
        }
        confirmLabel={isActing ? "Working..." : "Cancel Payment"}
        tone="danger"
        onConfirm={handlePaymentCancel}
        onCancel={() => {
          setPendingPaymentCancel(null);
          setPaymentCancelReason("");
        }}
      />

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={dialogCopy.title}
        message={
          pendingAction === "cancel" ? (
            <>
              <p style={{ marginBottom: "0.6rem" }}>
                {order.sale_number} will be marked Cancelled. This cannot be undone from here.
              </p>
              <textarea
                className="form-textarea"
                placeholder="Reason for cancelling (required)"
                value={cancelReason}
                onChange={(event) => setCancelReason(event.target.value)}
                rows={3}
                autoFocus
              />
              {actionError && <p className="sales-order-detail-page__dialog-error">{actionError}</p>}
            </>
          ) : (
            actionError || dialogCopy.message
          )
        }
        confirmLabel={isActing ? "Working..." : dialogCopy.confirmLabel}
        tone={dialogCopy.tone}
        onConfirm={handleConfirmAction}
        onCancel={() => {
          setPendingAction(null);
          setCancelReason("");
          setActionError("");
        }}
      />

      <OwnerVerificationDialog
        open={Boolean(ownerVerification.pending)}
        action={ownerVerification.pending?.action}
        targetId={ownerVerification.pending?.targetId}
        label={ownerVerification.pending?.label}
        onVerified={ownerVerification.handleVerified}
        onCancel={ownerVerification.cancel}
      />
    </div>
  );
}
