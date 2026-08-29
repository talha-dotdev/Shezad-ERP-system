import "./Modal.css";

/**
 * Generic modal shell — same overlay/panel structure as ConfirmDialog,
 * generalized for forms with more than a single textarea (Sales'
 * delivery/return/payment dialogs need multiple fields and a dynamic
 * item list, which doesn't fit ConfirmDialog's fixed two-button
 * footer + single message slot). Renders nothing when `open` is false.
 */
export default function Modal({ open, title, children, footer, onClose, width = "560px" }) {
  if (!open) return null;

  return (
    <div className="modal__overlay" role="presentation" onClick={onClose}>
      <div
        className="modal__panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        style={{ maxWidth: width }}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="modal__header">
          <h2 id="modal-title" className="modal__title">
            {title}
          </h2>
          <button type="button" className="modal__close" aria-label="Close" onClick={onClose}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M5.5 5.5l9 9M14.5 5.5l-9 9" strokeLinecap="round" />
            </svg>
          </button>
        </div>
        <div className="modal__body">{children}</div>
        {footer && <div className="modal__footer">{footer}</div>}
      </div>
    </div>
  );
}
