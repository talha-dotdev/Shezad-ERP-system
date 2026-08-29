import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import "./UserMenu.css";

function getInitials(fullName) {
  if (!fullName) return "U";
  const parts = fullName.trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase()).join("");
}

/**
 * Profile dropdown in the header. Reads the signed-in user from
 * AuthContext (already populated by the Phase 1 auth work) — no new auth
 * logic here, this just displays what's already there and reuses the
 * existing logout() action.
 *
 * SRS Section 12/20 — extended with "My Profile", "Change Password" (a
 * direct shortcut into My Profile's password section, per Section 20 —
 * password changing must never require hunting through Settings), and
 * "User & Access Management" (only rendered when the signed-in user
 * actually holds `user.manage` — never shown to someone who can't use
 * it, matching Section 12's "Do not show User & Access Management to
 * unauthorized users").
 */
export default function UserMenu() {
  const [isOpen, setIsOpen] = useState(false);
  const { user, logout, hasPermission } = useAuth();
  const navigate = useNavigate();

  const canManageUsers = hasPermission ? hasPermission("user.manage") : false;

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  function go(path) {
    setIsOpen(false);
    navigate(path);
  }

  return (
    <div className="user-menu">
      <button
        type="button"
        className="user-menu__trigger"
        aria-label="Account menu"
        aria-expanded={isOpen}
        onClick={() => setIsOpen((open) => !open)}
      >
        {user?.avatar_url ? (
          <img src={user.avatar_url} alt="" className="user-menu__avatar user-menu__avatar--image" />
        ) : (
          <span className="user-menu__avatar">{getInitials(user?.full_name)}</span>
        )}
        <span className="user-menu__name">{user?.full_name || "User"}</span>
        <svg className="user-menu__chevron" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
          <path d="M5.5 8 10 12.5 14.5 8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>

      {isOpen && (
        <>
          <button
            type="button"
            className="user-menu__backdrop"
            aria-label="Close account menu"
            onClick={() => setIsOpen(false)}
          />
          <div className="user-menu__panel" role="menu">
            <div className="user-menu__panel-header">
              <p className="user-menu__panel-name">{user?.full_name || "User"}</p>
              <p className="user-menu__panel-role">
                {user?.roles?.length ? user.roles.join(", ") : "—"}
              </p>
            </div>
            <button type="button" className="user-menu__item" role="menuitem" onClick={() => go("/profile")}>
              My Profile
            </button>
            <button
              type="button"
              className="user-menu__item"
              role="menuitem"
              onClick={() => go("/profile?section=password")}
            >
              Change Password
            </button>
            {canManageUsers && (
              <button
                type="button"
                className="user-menu__item"
                role="menuitem"
                onClick={() => go("/settings?tab=access")}
              >
                User &amp; Access Management
              </button>
            )}
            <button type="button" className="user-menu__item" role="menuitem" onClick={() => go("/settings")}>
              Settings
            </button>
            <button type="button" className="user-menu__item user-menu__item--danger" onClick={handleLogout} role="menuitem">
              Logout
            </button>
          </div>
        </>
      )}
    </div>
  );
}
