import { useState } from "react";
import "./NotificationBell.css";

/**
 * Presentational notification bell with an unread-count badge and a
 * dropdown of dummy items. Phase 2 scope: no backend, no real
 * notifications — see apps/accounts + a future apps.notifications
 * endpoint for that. This component only needs `count` and `items` props
 * to become real later.
 */
export default function NotificationBell({ items = [] }) {
  const [isOpen, setIsOpen] = useState(false);
  const unreadCount = items.length;

  return (
    <div className="notification-bell">
      <button
        type="button"
        className="notification-bell__trigger"
        aria-label="Notifications"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((open) => !open)}
      >
        <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
          <path d="M5 8.2a5 5 0 0 1 10 0c0 3.4 1.1 4.7 1.6 5.3H3.4c.5-.6 1.6-1.9 1.6-5.3Z" strokeLinejoin="round" />
          <path d="M8.2 16.4a1.9 1.9 0 0 0 3.6 0" strokeLinecap="round" />
        </svg>
        {unreadCount > 0 && <span className="notification-bell__badge">{unreadCount}</span>}
      </button>

      {isOpen && (
        <>
          <button
            type="button"
            className="notification-bell__backdrop"
            aria-label="Close notifications"
            onClick={() => setIsOpen(false)}
          />
          <div className="notification-bell__panel" role="menu">
            <p className="notification-bell__panel-title">Notifications</p>
            {items.length === 0 ? (
              <p className="notification-bell__empty">You&rsquo;re all caught up.</p>
            ) : (
              <ul className="notification-bell__list">
                {items.map((item) => (
                  <li key={item.id} className={`notification-bell__item notification-bell__item--${item.severity}`}>
                    <p className="notification-bell__item-type">{item.type}</p>
                    <p className="notification-bell__item-message">{item.message}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
