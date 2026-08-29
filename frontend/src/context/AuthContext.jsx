import { createContext, useContext, useState, useCallback, useEffect } from "react";
import {
  login as loginRequest,
  logout as logoutRequest,
  completeTwoFactorLogin,
} from "../api/authService.js";
import { verifyLogin, resendLoginOtp } from "../api/twoFactorService.js";
import { getUser, getAccessToken } from "../api/tokenStorage.js";
import { AUTH_EVENTS, onAuthEvent } from "../api/authEvents.js";

/**
 * Holds authentication state for the app: the current user, whether an
 * access token is present, and login/logout actions that keep React state
 * and localStorage/sessionStorage in sync.
 *
 * Initial state is read from storage so a page refresh doesn't lose the
 * session — Phase 1 completes this by also listening for the
 * SESSION_EXPIRED event axiosClient emits when a background token
 * refresh fails (refresh token expired, blacklisted, or missing), so an
 * expired session anywhere in the app immediately reflects here too and
 * shows one friendly, consistent message rather than a raw 401 bubbling
 * up from whichever request happened to trigger it.
 */
const AuthContext = createContext(undefined);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getUser());
  const [isAuthenticated, setIsAuthenticated] = useState(() => Boolean(getAccessToken()));
  const [sessionMessage, setSessionMessage] = useState("");

  useEffect(() => {
    return onAuthEvent(AUTH_EVENTS.SESSION_EXPIRED, (event) => {
      setUser(null);
      setIsAuthenticated(false);
      setSessionMessage(event.detail?.reason || "Your session has expired. Please sign in again.");
    });
  }, []);

  const login = useCallback(async (identifier, password, rememberMe = false) => {
    const data = await loginRequest(identifier, password, rememberMe);
    if (data.requiresTwoFactor) {
      // Credentials were correct, but a 2FA challenge is still
      // outstanding — caller (LoginPage) is expected to navigate to the
      // verification step with this info rather than treating it as a
      // completed sign-in.
      return data;
    }
    setUser(data.user);
    setIsAuthenticated(true);
    setSessionMessage("");
    return data;
  }, []);

  /** Phase 4 — completes sign-in after the person enters their 2FA code
   * (or a backup code) on the verification step. */
  const verifyTwoFactor = useCallback(
    async ({ preAuthToken, code, backupCode, trustDevice, deviceLabel, rememberMe }) => {
      const result = await verifyLogin({
        preAuthToken,
        code,
        backupCode,
        trustDevice,
        deviceLabel,
      });
      await completeTwoFactorLogin(result, rememberMe);
      setUser(result.user);
      setIsAuthenticated(true);
      setSessionMessage("");
      return result;
    },
    []
  );

  const resendTwoFactorLoginCode = useCallback(
    (preAuthToken) => resendLoginOtp(preAuthToken),
    []
  );

  const logout = useCallback(async () => {
    await logoutRequest();
    setUser(null);
    setIsAuthenticated(false);
  }, []);

  const clearSessionMessage = useCallback(() => setSessionMessage(""), []);

  /**
   * Phase 6 — Role Based Security. Checks the signed-in user's
   * `permission_codes` (from UserSerializer — see backend
   * apps.accounts.serializers.UserSerializer.get_permission_codes),
   * mirroring the backend's own "authorize by permission code, not role
   * name" rule (apps.core.permissions.HasPermissionCode). Used to hide
   * nav items/buttons the person can't act on, and by RequirePermission
   * to block a route entirely — but this is a UX convenience only, never
   * the actual security boundary: every protected endpoint still
   * enforces the same check server-side regardless of what the frontend
   * shows.
   */
  const hasPermission = useCallback(
    (code) => Boolean(user?.permission_codes?.includes(code)),
    [user]
  );

  const hasRole = useCallback(
    (roleName) => Boolean(user?.roles?.includes(roleName)),
    [user]
  );

  /**
   * My Profile — usersService.updateMyProfile/updateMyAvatar already
   * persist the updated user object to storage (tokenStorage.setUser)
   * so a page refresh picks it up, but that alone doesn't touch this
   * context's own `user` state, which is what the header/sidebar/user
   * menu actually render. ProfilePage calls this right after a
   * successful save so those update immediately, without a full reload.
   */
  const refreshUserFromStorage = useCallback(() => {
    setUser(getUser());
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated,
        login,
        verifyTwoFactor,
        resendTwoFactorLoginCode,
        logout,
        sessionMessage,
        clearSessionMessage,
        hasPermission,
        hasRole,
        refreshUserFromStorage,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
