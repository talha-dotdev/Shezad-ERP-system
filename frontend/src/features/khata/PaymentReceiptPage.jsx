import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getPaymentReceipt } from "../../api/khataService.js";
import useDocumentFooterText from "../../hooks/useDocumentFooterText.js";
import "./PaymentReceiptPage.css";

/**
 * Route: /khata/receipts/:source/:paymentId
 * :source is one of khata-payment | sales-payment | purchase-payment | loan-repayment
 * — same generic-by-source design as apps/khata/views.py::PaymentReceiptView,
 * since the printed layout (module brief Section 24) is identical
 * regardless of which underlying payment table the money movement lives in.
 */
export default function PaymentReceiptPage() {
  const { source, paymentId } = useParams();
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const footerText = useDocumentFooterText();

  const fetchReceipt = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getPaymentReceipt(source, paymentId);
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this receipt."));
    } finally {
      setIsLoading(false);
    }
  }, [source, paymentId]);

  useEffect(() => {
    fetchReceipt();
  }, [fetchReceipt]);

  if (isLoading) {
    return (
      <div className="payment-receipt-page">
        <p>Loading…</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="payment-receipt-page">
        <p className="payment-receipt-page__error">{error || "Receipt not found."}</p>
        <Link to="/khata/payments" className="btn btn--secondary">
          Back to Payments
        </Link>
      </div>
    );
  }

  return (
    <div className="payment-receipt-page">
      <div className="payment-receipt-page__toolbar">
        <Link to="/khata/payments" className="btn btn--secondary">
          &larr; Back
        </Link>
        <button type="button" className="btn btn--primary" onClick={() => window.print()}>
          Print / Download
        </button>
      </div>

      <div className="payment-receipt">
        {data.is_cancelled && <div className="payment-receipt__cancelled-banner">CANCELLED</div>}

        <div className="payment-receipt__header">
          <div className="payment-receipt__company">{data.company.name}</div>
          <div className="payment-receipt__label">PAYMENT RECEIPT</div>
        </div>

        <div className="payment-receipt__body">
          <div className="payment-receipt__row payment-receipt__row--highlight">
            <span className="payment-receipt__field-label">{data.party_label}</span>
            <span className="payment-receipt__field-value">{data.party_name}</span>
          </div>

          <div className="payment-receipt__row payment-receipt__row--amount">
            <span className="payment-receipt__field-label">Amount</span>
            <span className="payment-receipt__amount">{formatCurrency(data.amount)}</span>
          </div>

          <div className="payment-receipt__row">
            <span className="payment-receipt__field-label">Payment Method</span>
            <span className="payment-receipt__field-value">{data.payment_method}</span>
          </div>

          <div className="payment-receipt__row">
            <span className="payment-receipt__field-label">Against</span>
            <span className="payment-receipt__field-value">{data.against}</span>
          </div>

          {data.remaining_balance !== null && data.remaining_balance !== undefined && (
            <div className="payment-receipt__row">
              <span className="payment-receipt__field-label">{data.remaining_balance_label}</span>
              <span className="payment-receipt__field-value">{formatCurrency(data.remaining_balance)}</span>
            </div>
          )}

          <div className="payment-receipt__row">
            <span className="payment-receipt__field-label">Date</span>
            <span className="payment-receipt__field-value">{formatDate(data.payment_date)}</span>
          </div>

          <div className="payment-receipt__row">
            <span className="payment-receipt__field-label">Receipt No.</span>
            <span className="payment-receipt__field-value">{data.receipt_number}</span>
          </div>

          {data.recorded_by && (
            <div className="payment-receipt__row">
              <span className="payment-receipt__field-label">Recorded By</span>
              <span className="payment-receipt__field-value">{data.recorded_by}</span>
            </div>
          )}
        </div>

        <div className="payment-receipt__footer">{footerText}</div>
      </div>
    </div>
  );
}
