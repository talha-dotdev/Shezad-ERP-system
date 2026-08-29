import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  getMyProfile,
  updateMyProfile,
  updateMyAvatar,
  changePassword,
} from "../../api/usersService.js";
import { setTokens } from "../../api/tokenStorage.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import "./ProfilePage.css";

function getInitials(fullName) {
  if (!fullName) return "U";
  const parts = fullName.trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase()).join("");
}

function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return value;
  }
}

/**
 * My Profile (SRS Sections 1, 2, 11, 20). Reached from the top-right
 * user menu — shows the signed-in person's own info (with an editable
 * avatar/name/email/phone) and a "Change Password" section right below
 * it, exactly per Section 20 ("primary location should be top-right
 * menu > My Profile > Security / Change Password", never buried in
 * Settings). Neither section ever exposes role/permission/is_active
 * editing — those stay admin-only, in User & Access Management.
 */
export default function ProfilePage() {
  const { user, logout, refreshUserFromStorage } = useAuth();
  const { showToast } = useToast();
  const [searchParams] = useSearchParams();
  const fileInputRef = useRef(null);

  const [profile, setProfile] = useState(user);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  // --- Profile info edit state --------------------------------------------
  const [isEditingInfo, setIsEditingInfo] = useState(false);
  const [infoForm, setInfoForm] = useState({ full_name: "", email: "", phone: "" });
  const [infoErrors, setInfoErrors] = useState(null);
  const [isSavingInfo, setIsSavingInfo] = useState(false);
  const [isUploadingAvatar, setIsUploadingAvatar] = useState(false);

  // --- Change password state ----------------------------------------------
  const [passwordForm, setPasswordForm] = useState({
    current_password: "",
    new_password: "",
    new_password_confirm: "",
  });
  const [showPassword, setShowPassword] = useState({ current: false, next: false, confirm: false });
  const [passwordErrors, setPasswordErrors] = useState(null);
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  const [passwordSuccess, setPasswordSuccess] = useState("");

  const load = useCallback(async () => {
    setIsLoading(true);
    setLoadError("");
    try {
      const data = await getMyProfile();
      setProfile(data);
      setInfoForm({
        full_name: data.full_name || "",
        email: data.email || "",
        phone: data.phone || "",
      });
    } catch (error) {
      setLoadError(getApiErrorMessage(error, "Couldn't load your profile."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Deep-link support: /profile?section=password scrolls straight to the
  // Change Password card — used by the "Change Password" user-menu item
  // so it doesn't have to duplicate this whole page.
  useEffect(() => {
    if (searchParams.get("section") === "password") {
      document.getElementById("change-password-card")?.scrollIntoView({ block: "start" });
    }
  }, [searchParams, isLoading]);

  function startEditingInfo() {
    setInfoForm({
      full_name: profile?.full_name || "",
      email: profile?.email || "",
      phone: profile?.phone || "",
    });
    setInfoErrors(null);
    setIsEditingInfo(true);
  }

  async function handleSaveInfo(event) {
    event.preventDefault();
    setInfoErrors(null);
    setIsSavingInfo(true);
    try {
      const updated = await updateMyProfile(infoForm);
      setProfile((prev) => ({ ...prev, ...updated }));
      refreshUserFromStorage();
      setIsEditingInfo(false);
      showToast?.("Profile updated.");
    } catch (error) {
      setInfoErrors(getApiFieldErrors(error));
      showToast?.(getApiErrorMessage(error, "Couldn't update your profile."), { variant: "error" });
    } finally {
      setIsSavingInfo(false);
    }
  }

  async function handleAvatarChange(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setIsUploadingAvatar(true);
    try {
      const updated = await updateMyAvatar(file);
      setProfile((prev) => ({ ...prev, ...updated }));
      refreshUserFromStorage();
      showToast?.("Profile picture updated.");
    } catch (error) {
      showToast?.(getApiErrorMessage(error, "Couldn't upload that picture."), { variant: "error" });
    } finally {
      setIsUploadingAvatar(false);
    }
  }

  async function handleChangePassword(event) {
    event.preventDefault();
    setPasswordErrors(null);
    setPasswordSuccess("");
    setIsChangingPassword(true);
    try {
      const data = await changePassword({
        currentPassword: passwordForm.current_password,
        newPassword: passwordForm.new_password,
        newPasswordConfirm: passwordForm.new_password_confirm,
      });
      // The backend rotates this session onto a fresh token pair as part
      // of a successful change (see ChangePasswordView) — persist it so
      // the person stays signed in on this device without interruption.
      setTokens({ access: data.access, refresh: data.refresh });
      setPasswordForm({ current_password: "", new_password: "", new_password_confirm: "" });
      setPasswordSuccess("Your password has been changed. You're still signed in on this device.");
      showToast?.("Password changed successfully.");
    } catch (error) {
      setPasswordErrors(getApiFieldErrors(error));
      showToast?.(getApiErrorMessage(error, "Couldn't change your password."), { variant: "error" });
    } finally {
      setIsChangingPassword(false);
    }
  }

  if (isLoading) {
    return (
      <div className="profile-page">
        <div className="profile-page__loading">Loading your profile…</div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="profile-page">
        <div className="profile-page__error">{loadError}</div>
      </div>
    );
  }

  return (
    <div className="profile-page">
      <div className="profile-card">
        <div className="profile-card__banner" />
        <div className="profile-card__body">
          <div className="profile-avatar">
            {profile?.avatar_url ? (
              <img src={profile.avatar_url} alt="" className="profile-avatar__image" />
            ) : (
              <span className="profile-avatar__fallback">{getInitials(profile?.full_name)}</span>
            )}
            <button
              type="button"
              className="profile-avatar__edit"
              onClick={() => fileInputRef.current?.click()}
              disabled={isUploadingAvatar}
              aria-label="Change profile picture"
            >
              {isUploadingAvatar ? "…" : "✎"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              hidden
              onChange={handleAvatarChange}
            />
          </div>

          <div className="profile-card__identity">
            <h1 className="profile-card__name">{profile?.full_name}</h1>
            <div className="profile-card__badges">
              {(profile?.roles?.length ? profile.roles : ["No role assigned"]).map((role) => (
                <span key={role} className="profile-badge profile-badge--role">
                  {role}
                </span>
              ))}
              <span
                className={`profile-badge ${
                  profile?.is_active ? "profile-badge--active" : "profile-badge--inactive"
                }`}
              >
                {profile?.is_active ? "Active" : "Inactive"}
              </span>
            </div>
          </div>

          {!isEditingInfo && (
            <button type="button" className="profile-card__edit-btn" onClick={startEditingInfo}>
              Edit Profile
            </button>
          )}
        </div>

        {!isEditingInfo ? (
          <dl className="profile-details">
            <div className="profile-details__row">
              <dt>Username / Phone</dt>
              <dd>{profile?.phone}</dd>
            </div>
            <div className="profile-details__row">
              <dt>Email</dt>
              <dd>{profile?.email || "—"}</dd>
            </div>
            <div className="profile-details__row">
              <dt>Date Joined</dt>
              <dd>{formatDateTime(profile?.created_at)}</dd>
            </div>
            <div className="profile-details__row">
              <dt>Last Login</dt>
              <dd>{formatDateTime(profile?.last_login_at)}</dd>
            </div>
          </dl>
        ) : (
          <form className="profile-form" onSubmit={handleSaveInfo}>
            <div className="profile-form__grid">
              <label className="profile-form__field">
                <span>Full Name</span>
                <input
                  type="text"
                  value={infoForm.full_name}
                  onChange={(e) => setInfoForm((f) => ({ ...f, full_name: e.target.value }))}
                  required
                />
                {infoErrors?.full_name && (
                  <span className="profile-form__error">{infoErrors.full_name[0]}</span>
                )}
              </label>
              <label className="profile-form__field">
                <span>Phone</span>
                <input
                  type="text"
                  value={infoForm.phone}
                  onChange={(e) => setInfoForm((f) => ({ ...f, phone: e.target.value }))}
                  required
                />
                {infoErrors?.phone && (
                  <span className="profile-form__error">{infoErrors.phone[0]}</span>
                )}
              </label>
              <label className="profile-form__field">
                <span>Email</span>
                <input
                  type="email"
                  value={infoForm.email}
                  onChange={(e) => setInfoForm((f) => ({ ...f, email: e.target.value }))}
                />
                {infoErrors?.email && (
                  <span className="profile-form__error">{infoErrors.email[0]}</span>
                )}
              </label>
            </div>
            <div className="profile-form__actions">
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => setIsEditingInfo(false)}
                disabled={isSavingInfo}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn--primary" disabled={isSavingInfo}>
                {isSavingInfo ? "Saving…" : "Save Changes"}
              </button>
            </div>
          </form>
        )}
      </div>

      <div className="profile-card" id="change-password-card">
        <div className="profile-card__header">
          <h2>Change Password</h2>
          <p>Update the password you use to sign in to this account.</p>
        </div>
        <form className="password-form" onSubmit={handleChangePassword}>
          <label className="profile-form__field">
            <span>Current Password</span>
            <div className="password-input">
              <input
                type={showPassword.current ? "text" : "password"}
                value={passwordForm.current_password}
                onChange={(e) =>
                  setPasswordForm((f) => ({ ...f, current_password: e.target.value }))
                }
                autoComplete="current-password"
                required
              />
              <button
                type="button"
                className="password-input__toggle"
                onClick={() => setShowPassword((s) => ({ ...s, current: !s.current }))}
              >
                {showPassword.current ? "Hide" : "Show"}
              </button>
            </div>
            {passwordErrors?.current_password && (
              <span className="profile-form__error">{passwordErrors.current_password[0]}</span>
            )}
          </label>

          <label className="profile-form__field">
            <span>New Password</span>
            <div className="password-input">
              <input
                type={showPassword.next ? "text" : "password"}
                value={passwordForm.new_password}
                onChange={(e) => setPasswordForm((f) => ({ ...f, new_password: e.target.value }))}
                autoComplete="new-password"
                required
              />
              <button
                type="button"
                className="password-input__toggle"
                onClick={() => setShowPassword((s) => ({ ...s, next: !s.next }))}
              >
                {showPassword.next ? "Hide" : "Show"}
              </button>
            </div>
            {passwordErrors?.new_password && (
              <span className="profile-form__error">{passwordErrors.new_password[0]}</span>
            )}
          </label>

          <label className="profile-form__field">
            <span>Confirm New Password</span>
            <div className="password-input">
              <input
                type={showPassword.confirm ? "text" : "password"}
                value={passwordForm.new_password_confirm}
                onChange={(e) =>
                  setPasswordForm((f) => ({ ...f, new_password_confirm: e.target.value }))
                }
                autoComplete="new-password"
                required
              />
              <button
                type="button"
                className="password-input__toggle"
                onClick={() => setShowPassword((s) => ({ ...s, confirm: !s.confirm }))}
              >
                {showPassword.confirm ? "Hide" : "Show"}
              </button>
            </div>
            {passwordErrors?.new_password_confirm && (
              <span className="profile-form__error">{passwordErrors.new_password_confirm[0]}</span>
            )}
          </label>

          {passwordErrors?.non_field_errors && (
            <p className="profile-form__error profile-form__error--block">
              {passwordErrors.non_field_errors[0]}
            </p>
          )}
          {passwordSuccess && <p className="password-form__success">{passwordSuccess}</p>}

          <div className="profile-form__actions">
            <button type="submit" className="btn btn--primary" disabled={isChangingPassword}>
              {isChangingPassword ? "Changing…" : "Change Password"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
