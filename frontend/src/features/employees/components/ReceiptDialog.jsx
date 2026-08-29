import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import { formatCurrency, formatDate } from "../../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../../utils/apiError.js";
import { getPaymentReceipt } from "../../../api/employeesService.js";
import useDocumentFooterText from "../../../hooks/useDocumentFooterText.js";
import "./EmployeeDialogs.css";

export default function ReceiptDialog({ open, entryId, onClose }) {
  const [receipt, setReceipt] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const footerText = useDocumentFooterText();

  // Scopes the "hide everything except the receipt" print rule (see
  // EmployeeDialogs.css) to only apply while this dialog is actually
  // open — without this, a body-wide print rule would leak and break
  // printing on every other page of the app once this component had
  // mounted once.
  useEffect(() => {
    if (open) {
      document.body.classList.add("printing-employee-receipt");
    }
    return () => {
      document.body.classList.remove("printing-employee-receipt");
    };
  }, [open]);

  useEffect(() => {
    if (!open || !entryId) return;
    setIsLoading(true);
    setError("");
    setReceipt(null);
    getPaymentReceipt(entryId)
      .then(setReceipt)
      .catch((err) => setError(getApiErrorMessage(err, "Couldn't load the receipt.")))
      .finally(() => setIsLoading(false));
  }, [open, entryId]);

  return (
    <Modal
      open={open}
      title="Payment Receipt"
      onClose={onClose}
      width="420px"
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Close
          </button>
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => window.print()}
            disabled={!receipt}
          >
            Print
          </button>
        </>
      }
    >
      {isLoading && <p className="employee-dialog__hint">Loading receipt...</p>}
      {error && <p className="employee-dialog__error">{error}</p>}

      {receipt && (
        <div className="employee-receipt">
          <div className="employee-receipt__header">
            <div className="employee-receipt__company">{receipt.company?.name}</div>
            <div className="employee-receipt__title">Employee Payment Receipt</div>
          </div>

          {receipt.payment.is_cancelled && (
            <p className="employee-receipt__cancelled">This payment has been cancelled</p>
          )}

          <dl className="employee-receipt__rows">
            <div className="employee-receipt__row">
              <dt>Employee</dt>
              <dd>
                {receipt.employee.full_name} ({receipt.employee.employee_code})
              </dd>
            </div>
            <div className="employee-receipt__row">
              <dt>Payment Type</dt>
              <dd>
                {receipt.payment.entry_type_display}
                {receipt.payment.period_label ? ` — ${receipt.payment.period_label}` : ""}
              </dd>
            </div>
            {receipt.payment.gross_amount > 0 && (
              <div className="employee-receipt__row">
                <dt>Gross Amount</dt>
                <dd>{formatCurrency(receipt.payment.gross_amount)}</dd>
              </div>
            )}
            {receipt.payment.advance_deduction > 0 && (
              <div className="employee-receipt__row employee-receipt__row--deduction">
                <dt>Advance Deduction</dt>
                <dd>-{formatCurrency(receipt.payment.advance_deduction)}</dd>
              </div>
            )}
            <div className="employee-receipt__row employee-receipt__row--total">
              <dt>Net Paid</dt>
              <dd>{formatCurrency(receipt.payment.net_paid)}</dd>
            </div>
            <div className="employee-receipt__row">
              <dt>Payment Method</dt>
              <dd>{receipt.payment.payment_method_display}</dd>
            </div>
            <div className="employee-receipt__row">
              <dt>Payment Date</dt>
              <dd>{formatDate(receipt.payment.payment_date)}</dd>
            </div>
            {receipt.payment.reference && (
              <div className="employee-receipt__row">
                <dt>Reference</dt>
                <dd>{receipt.payment.reference}</dd>
              </div>
            )}
            {receipt.payment.recorded_by && (
              <div className="employee-receipt__row">
                <dt>Recorded By</dt>
                <dd>{receipt.payment.recorded_by}</dd>
              </div>
            )}
          </dl>

          <p className="employee-receipt__footer">{footerText}</p>
        </div>
      )}
    </Modal>
  );
}
