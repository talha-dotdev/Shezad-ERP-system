import { BrowserRouter, Routes, Route, Navigate, useNavigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext.jsx";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import DashboardLayout from "./components/layout/DashboardLayout.jsx";
import StepUpGuard from "./components/security/StepUpGuard.jsx";
import ProtectedRoute from "./components/auth/ProtectedRoute.jsx";
import RequirePermission from "./components/auth/RequirePermission.jsx";
import LoginPage from "./features/auth/LoginPage.jsx";
import TwoFactorVerifyPage from "./features/auth/TwoFactorVerifyPage.jsx";
import ForgotPasswordPage from "./features/auth/ForgotPasswordPage.jsx";
import ResetPasswordPage from "./features/auth/ResetPasswordPage.jsx";
import DashboardPage from "./features/dashboard/DashboardPage.jsx";
import CustomersListPage from "./features/customers/CustomersListPage.jsx";
import CustomerFormPage from "./features/customers/CustomerFormPage.jsx";
import CustomerProfilePage from "./features/customers/CustomerProfilePage.jsx";
import TwoFactorSettingsPage from "./features/security/TwoFactorSettingsPage.jsx";
import SessionsPage from "./features/security/SessionsPage.jsx";
import LoginHistoryPage from "./features/security/LoginHistoryPage.jsx";
import SuppliersListPage from "./features/suppliers/SuppliersListPage";
/**
 * Phase 5 — wraps the Customers routes' content with a re-authentication
 * check. A small local component (rather than inlining) so it can call
 * useNavigate() for the dialog's "Cancel" action, which sends the person
 * back to the dashboard instead of leaving them on a blank protected page.
 */
function CustomersStepUpGuard({ children }) {
  const navigate = useNavigate();
  return (
    <StepUpGuard
      scope="customers"
      label="The Customers module"
      onCancelNavigate={() => navigate("/dashboard", { replace: true })}
    >
      {children}
    </StepUpGuard>
  );
}

/**
 * Every authenticated route below is wrapped, innermost-out, as:
 *   ProtectedRoute -> DashboardLayout -> [RequirePermission ->] [StepUpGuard ->] Page
 *
 * ProtectedRoute (Phase 6) is now the outermost layer on every route past
 * /login — previously nothing stopped an unauthenticated visitor from
 * navigating straight to /dashboard or /customers by URL; the page would
 * just fail its first API call with a 401. Now that redirects to /login
 * before any page content renders.
 *
 * RequirePermission (Phase 6) additionally gates the Customers routes on
 * the `customer.view` permission code, mirroring the backend's own
 * HasPermissionCode check (apps/customers/views.py) — someone whose role
 * doesn't include it now sees a clear "you don't have access" panel
 * instead of a page that would just 403 on every request.
 *
 * StepUpGuard (Phase 5, unchanged) still sits innermost on Customers,
 * since re-authentication is a separate, time-boxed check on top of
 * (not instead of) already having permission to be there at all.
 *
 * Suppliers/Inventory/etc. are still NOT added yet, since those pages
 * don't exist (their sidebar nav links simply go nowhere until each is
 * built in its own sprint).
 */
export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/verify-2fa" element={<TwoFactorVerifyPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password/:token" element={<ResetPasswordPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <DashboardPage />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/security/2fa"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <TwoFactorSettingsPage />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/security/sessions"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <SessionsPage />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/security/login-history"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <LoginHistoryPage />
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/customers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="customer.view">
                      <CustomersStepUpGuard>
                        <CustomersListPage />
                      </CustomersStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/customers/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="customer.create">
                      <CustomersStepUpGuard>
                        <CustomerFormPage />
                      </CustomersStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/customers/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="customer.view">
                      <CustomersStepUpGuard>
                        <CustomerProfilePage />
                      </CustomersStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/customers/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="customer.update">
                      <CustomersStepUpGuard>
                        <CustomerFormPage />
                      </CustomersStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route path="/" element={<Navigate to="/login" replace />} />
            <Route path="/suppliers" element={<ProtectedRoute><SuppliersListPage /></ProtectedRoute>} />
<Route path="/suppliers/new" element={<ProtectedRoute requirePermission="supplier.create"><SuppliersListPage /></ProtectedRoute>} /> 
{/* Note: You will need to create the Form component later, but this route prevents a crash */}
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
