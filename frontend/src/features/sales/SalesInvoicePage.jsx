import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getSalesInvoice } from "../../api/salesService.js";
import "./SalesInvoicePage.css";

function statusLabel(value) {
  return (value || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function SalesInvoicePage() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchInvoice = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getSalesInvoice(id);
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this invoice."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchInvoice();
  }, [fetchInvoice]);

  if (isLoading) {
    return (
      <div className="sales-invoice-page">
        <p>Loading...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="sales-invoice-page">
        <p className="sales-invoice-page__error">{error || "Invoice not found."}</p>
        <Link to={`/sales/orders/${id}`} className="btn btn--secondary">
          Back to Sale
        </Link>
      </div>
    );
  }

  const { company, sale } = data;

  return (
    <div className="sales-invoice-page">
      <div className="sales-invoice-page__toolbar">
        <Link to={`/sales/orders/${id}`} className="btn btn--secondary">
          &larr; Back to Sale
        </Link>
        <button type="button" className="btn btn--primary" onClick={() => window.print()}>
          Print / Download
        </button>
      </div>

      <div className="sales-invoice">
        <div className="sales-invoice__header">
          <div className="sales-invoice__company">
            {company.logo_url && <img src={company.logo_url} alt="" className="sales-invoice__logo" />}
            <div>
              <div className="sales-invoice__company-name">{company.name}</div>
              {company.address && <div className="sales-invoice__company-detail">{company.address}</div>}
              {company.phone && <div className="sales-invoice__company-detail">{company.phone}</div>}
            </div>
          </div>
          <div className="sales-invoice__meta">
            <div className="sales-invoice__invoice-label">INVOICE</div>
            <div className="sales-invoice__sale-number">{sale.sale_number}</div>
            <div className="sales-invoice__meta-row">Date: {formatDate(sale.sale_date)}</div>
            <div className="sales-invoice__meta-row">Status: {statusLabel(sale.payment_status)}</div>
          </div>
        </div>

        <div className="sales-invoice__parties">
          <div>
            <div className="sales-invoice__section-label">Bill To</div>
            <div className="sales-invoice__customer-name">
              {sale.customer?.name || sale.customer_name || "Walk-in Customer"}
            </div>
            {(sale.customer?.phone || sale.walk_in_customer_phone) && (
              <div>{sale.customer?.phone || sale.walk_in_customer_phone}</div>
            )}
          </div>
          <div>
            <div className="sales-invoice__section-label">Details</div>
            <div>Warehouse: {sale.warehouse_name}</div>
            <div>Payment Terms: {statusLabel(sale.payment_terms)}</div>
            {sale.due_date && <div>Due: {formatDate(sale.due_date)}</div>}
          </div>
        </div>

        <table className="sales-invoice__items">
          <thead>
            <tr>
              <th>Item</th>
              <th>Qty</th>
              <th>Rate</th>
              <th>Discount</th>
              <th>Tax</th>
              <th>Total</th>
            </tr>
          </thead>
          <tbody>
            {sale.items.map((line) => (
              <tr key={line.id}>
                <td>{line.item?.name}</td>
                <td>
                  {line.quantity_ordered} {line.unit}
                </td>
                <td>{formatCurrency(line.rate)}</td>
                <td>{formatCurrency(line.discount)}</td>
                <td>{formatCurrency(line.tax)}</td>
                <td>{formatCurrency(line.line_total)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="sales-invoice__totals">
          <div className="sales-invoice__totals-row">
            <span>Subtotal</span>
            <span>{formatCurrency(sale.subtotal)}</span>
          </div>
          <div className="sales-invoice__totals-row">
            <span>Discount</span>
            <span>-{formatCurrency(sale.discount)}</span>
          </div>
          <div className="sales-invoice__totals-row">
            <span>Tax</span>
            <span>{formatCurrency(sale.tax)}</span>
          </div>
          <div className="sales-invoice__totals-row">
            <span>Transport</span>
            <span>{formatCurrency(sale.transport_charges)}</span>
          </div>
          <div className="sales-invoice__totals-row">
            <span>Other Charges</span>
            <span>{formatCurrency(sale.other_charges)}</span>
          </div>
          <div className="sales-invoice__totals-row sales-invoice__totals-row--grand">
            <span>Grand Total</span>
            <span>{formatCurrency(sale.grand_total)}</span>
          </div>
          <div className="sales-invoice__totals-row">
            <span>Amount Paid</span>
            <span>{formatCurrency(sale.amount_paid)}</span>
          </div>
          <div className="sales-invoice__totals-row sales-invoice__totals-row--due">
            <span>Amount Due</span>
            <span>{formatCurrency(sale.amount_due)}</span>
          </div>
        </div>

        {sale.notes && (
          <div className="sales-invoice__notes">
            <div className="sales-invoice__section-label">Notes</div>
            <p>{sale.notes}</p>
          </div>
        )}

        <div className="sales-invoice__return-policy">
          <strong>NOTE:</strong> Without this bill, returns will not be considered.
        </div>

        <div className="sales-invoice__signature">
          <div className="sales-invoice__signature-line" />
          <div>Authorized Signature</div>
        </div>

        <div className="sales-invoice__footer-credit">Made with love by TALHA</div>
      </div>
    </div>
  );
}
