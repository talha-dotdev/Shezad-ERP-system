import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext.jsx";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import { ToastProvider } from "./context/ToastContext.jsx";
import DashboardLayout from "./components/layout/DashboardLayout.jsx";
// StepUpGuard (re-authentication on Customers/Sales/Settings) is
// currently disabled per request — CustomersStepUpGuard/SalesStepUpGuard/
// SettingsStepUpGuard below are pure passthroughs, so this import is no
// longer used. Left commented out (rather than deleting
// StepUpGuard.jsx/useStepUpGuard.js/ReAuthDialog.jsx) so it's a one-line
// change to bring back if wanted later.
// import StepUpGuard from "./components/security/StepUpGuard.jsx";
import ProtectedRoute from "./components/auth/ProtectedRoute.jsx";
import RequirePermission from "./components/auth/RequirePermission.jsx";
import LoginPage from "./features/auth/LoginPage.jsx";
import TwoFactorVerifyPage from "./features/auth/TwoFactorVerifyPage.jsx";
import ForgotPasswordPage from "./features/auth/ForgotPasswordPage.jsx";
import DashboardPage from "./features/dashboard/DashboardPage.jsx";
import CustomersListPage from "./features/customers/CustomersListPage.jsx";
import CustomerFormPage from "./features/customers/CustomerFormPage.jsx";
import CustomerProfilePage from "./features/customers/CustomerProfilePage.jsx";
import TwoFactorSettingsPage from "./features/security/TwoFactorSettingsPage.jsx";
import SessionsPage from "./features/security/SessionsPage.jsx";
import LoginHistoryPage from "./features/security/LoginHistoryPage.jsx";
import SuppliersListPage from "./features/suppliers/SuppliersListPage.jsx";
import SupplierFormPage from "./features/suppliers/SupplierFormPage.jsx";
import SupplierDetailPage from "./features/suppliers/SupplierDetailPage.jsx";
import InventoryOverviewPage from "./features/inventory/InventoryOverviewPage.jsx";
import ItemsListPage from "./features/inventory/ItemsListPage.jsx";
import ItemFormPage from "./features/inventory/ItemFormPage.jsx";
import ItemDetailPage from "./features/inventory/ItemDetailPage.jsx";
import StockPage from "./features/inventory/StockPage.jsx";
import WarehousesPage from "./features/inventory/WarehousesPage.jsx";
import MovementsPage from "./features/inventory/MovementsPage.jsx";
import TransfersPage from "./features/inventory/TransfersPage.jsx";
import EmployeesListPage from "./features/employees/EmployeesListPage.jsx";
import EmployeeFormPage from "./features/employees/EmployeeFormPage.jsx";
import EmployeeDetailPage from "./features/employees/EmployeeDetailPage.jsx";
import DepartmentsPage from "./features/employees/DepartmentsPage.jsx";
import DesignationsPage from "./features/employees/DesignationsPage.jsx";
import AttendancePage from "./features/employees/AttendancePage.jsx";
import AttendanceHistoryPage from "./features/employees/AttendanceHistoryPage.jsx";
import SalesOrdersListPage from "./features/sales/SalesOrdersListPage.jsx";
import SalesOrderFormPage from "./features/sales/SalesOrderFormPage.jsx";
import SalesOrderDetailPage from "./features/sales/SalesOrderDetailPage.jsx";
import SalesInvoicePage from "./features/sales/SalesInvoicePage.jsx";
import SalesDashboardPage from "./features/sales/SalesDashboardPage.jsx";
import SalesReturnsListPage from "./features/sales/SalesReturnsListPage.jsx";
import PurchasesListPage from "./features/purchases/PurchasesListPage.jsx";
import PurchaseFormPage from "./features/purchases/PurchaseFormPage.jsx";
import PurchaseDetailPage from "./features/purchases/PurchaseDetailPage.jsx";
import PurchaseDashboardPage from "./features/purchases/PurchaseDashboardPage.jsx";
import PurchaseReturnsListPage from "./features/purchases/PurchaseReturnsListPage.jsx";
import KhataDashboardPage from "./features/khata/KhataDashboardPage.jsx";
import CustomerKhataPage from "./features/khata/CustomerKhataPage.jsx";
import SupplierKhataPage from "./features/khata/SupplierKhataPage.jsx";
import SalaryDashboardPage from "./features/employees/SalaryDashboardPage.jsx";
import EmployeeKhataPage from "./features/employees/EmployeeKhataPage.jsx";
import LoansListPage from "./features/khata/LoansListPage.jsx";
import LoanDetailPage from "./features/khata/LoanDetailPage.jsx";
import PaymentsPage from "./features/khata/PaymentsPage.jsx";
import AdjustmentsPage from "./features/khata/AdjustmentsPage.jsx";
import TransactionsPage from "./features/khata/TransactionsPage.jsx";
import PaymentReceiptPage from "./features/khata/PaymentReceiptPage.jsx";
import BusinessOverviewPage from "./features/reports/BusinessOverviewPage.jsx";
import SalesReportPage from "./features/reports/SalesReportPage.jsx";
import PurchaseReportPage from "./features/reports/PurchaseReportPage.jsx";
import InventoryReportPage from "./features/reports/InventoryReportPage.jsx";
import EmployeeReportPage from "./features/reports/EmployeeReportPage.jsx";
import KhataReportPage from "./features/reports/KhataReportPage.jsx";
import PaymentReportPage from "./features/reports/PaymentReportPage.jsx";
import ReturnsAdjustmentsReportPage from "./features/reports/ReturnsAdjustmentsReportPage.jsx";
import StatementsPage from "./features/reports/StatementsPage.jsx";
import SettingsPage from "./features/settings/SettingsPage.jsx";
import ProfilePage from "./features/profile/ProfilePage.jsx";
/**
 * Phase 5 — wraps the Customers routes' content with a re-authentication
 * check.
 *
 * DISABLED (per request): now a pure passthrough. The re-auth mechanics
 * (StepUpGuard, useStepUpGuard.js, ReAuthDialog) are left in place on
 * disk rather than deleted, so this can be turned back on later just by
 * restoring the <StepUpGuard> wrapper below — but as-is, opening
 * Customers never asks for a password.
 */
function CustomersStepUpGuard({ children }) {
  return children;
}

/**
 * Same shape as CustomersStepUpGuard above.
 *
 * DISABLED (per request): pure passthrough — see CustomersStepUpGuard.
 */
function SalesStepUpGuard({ children }) {
  return children;
}

/**
 * Settings module (Phase 1) — same shape as CustomersStepUpGuard/
 * SalesStepUpGuard.
 *
 * DISABLED (per request): pure passthrough — see CustomersStepUpGuard.
 */
function SettingsStepUpGuard({ children }) {
  return children;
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
        <ToastProvider>
          <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/verify-2fa" element={<TwoFactorVerifyPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            {/* Phase 3 (rebuilt — OTP, not a link): Forgot Password no
                longer emails a link, so there's no token in the URL to
                route on — ForgotPasswordPage now handles every step
                (request code -> verify code -> new password) itself.
                ResetPasswordPage.jsx is kept on disk but unreferenced. */}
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
            {/* My Profile (SRS Sections 1/2/11/20) — every authenticated
                user, no RequirePermission/StepUpGuard: this is the
                account's own self-service page (info + avatar + change
                password), not an admin surface. Reached from the
                top-right user menu (see UserMenu.jsx). */}
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <ProfilePage />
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
            {/*
              Suppliers routes follow the exact same wrapping order as
              Customers above (ProtectedRoute -> DashboardLayout ->
              RequirePermission -> Page). Two bugs from the previous
              version are fixed here:
              1. `/suppliers` and `/suppliers/new` both rendered
                 SuppliersListPage — there was no way to reach a create
                 form at all.
              2. Neither route was wrapped in DashboardLayout, so the
                 page rendered with no sidebar/topbar, and neither was
                 wrapped in RequirePermission, so ProtectedRoute's
                 `requirePermission` prop (which doesn't exist on that
                 component) silently did nothing — any authenticated
                 user could reach the page from the URL bar regardless
                 of role.
              Suppliers isn't in STEP_UP_PROTECTED_SCOPES (only
              "customers" is, by default — see config/settings.py), so
              no StepUpGuard wrapper here, matching that config.
            */}
            <Route
              path="/suppliers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="supplier.view">
                      <SuppliersListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/suppliers/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="supplier.create">
                      <SupplierFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/suppliers/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="supplier.view">
                      <SupplierDetailPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/suppliers/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="supplier.update">
                      <SupplierFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/*
              Inventory (Phase 1: Overview + Items list only — Stock,
              Movements, Transfers, and the Item Detail page are later
              phases per the module build plan). No StepUpGuard here:
              settings.STEP_UP_PROTECTED_SCOPES doesn't list "inventory",
              matching Suppliers' own choice above.
            */}
            <Route
              path="/inventory"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <InventoryOverviewPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/inventory/items"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <ItemsListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* These two were missing — ItemsListPage's "Add Item" button
                and each row's "Edit" link both navigate here, but no
                route/page ever existed for either, so both were dead
                clicks. */}
            <Route
              path="/inventory/items/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.create">
                      <ItemFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/inventory/items/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.update">
                      <ItemFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Phase 4: real Item Detail page — replaces the earlier
                TEMPORARY redirect-to-Edit stand-in. ItemsListPage's
                item-name link and "View" button both point here. */}
            <Route
              path="/inventory/items/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <ItemDetailPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Phase 2: Stock levels + read-only movement ledger. Receive/
                Issue/Adjust actions on the Stock page are gated inside
                StockPage.jsx itself via hasPermission("inventory.adjust"),
                matching how action buttons (not whole pages) are gated
                elsewhere (e.g. Suppliers' block/verify actions). */}
            <Route
              path="/inventory/stock"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <StockPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Warehouses previously had no frontend page at all — the
                backend API always supported it, but there was no way to
                create one, which is why Stock had nowhere to attach a
                new Item's opening quantity. inventory.view is enough to
                see the list; Add/Deactivate are gated inside the page
                itself via hasPermission("inventory.manage"), same
                pattern as Stock's inventory.adjust gating below. */}
            <Route
              path="/inventory/warehouses"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <WarehousesPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/inventory/movements"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <MovementsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Phase 3: Stock Transfers. Page itself only needs
                inventory.view to be visible; the New Transfer button and
                row actions (submit/complete/cancel/delete) are gated
                inside TransfersPage.jsx via hasPermission("inventory.transfer"),
                same pattern as Stock's inventory.adjust gating above. */}
            <Route
              path="/inventory/transfers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="inventory.view">
                      <TransfersPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Employees / Basic HR module. Same wrapping order as every
                other module (ProtectedRoute -> DashboardLayout ->
                RequirePermission -> Page). Static paths
                (new/departments/designations/attendance/attendance/history)
                are listed before the dynamic /employees/:id routes so they
                never get swallowed by the :id param — same ordering
                Customers/Inventory already follow above. Departments and
                Designations pages only require employee.view to be visible;
                their own Add/Deactivate actions are gated inside each page
                via hasPermission("employee.create"/"employee.update"), same
                pattern as Inventory's WarehousesPage. */}
            <Route
              path="/employees"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.view">
                      <EmployeesListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.create">
                      <EmployeeFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/departments"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.view">
                      <DepartmentsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/designations"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.view">
                      <DesignationsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/attendance"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="attendance.view">
                      <AttendancePage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/attendance/history"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="attendance.view">
                      <AttendanceHistoryPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Salary / Employee Khata — a static path (/employees/salary)
                so it must come before the dynamic /employees/:id route
                below, same reasoning as attendance/departments/designations
                above. */}
            <Route
              path="/employees/salary"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.salary.view">
                      <SalaryDashboardPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.view">
                      <EmployeeDetailPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.update">
                      <EmployeeFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/employees/:id/khata"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="employee.salary.view">
                      <EmployeeKhataPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/*
              Sales module. Same wrapping order as Customers
              (ProtectedRoute -> DashboardLayout -> RequirePermission ->
              StepUpGuard -> Page) since Sales is also in
              STEP_UP_PROTECTED_SCOPES. /sales is now the Dashboard
              (landing page), matching how /inventory lands on its own
              Overview — Orders and Returns moved to their own paths so
              SalesTabs.jsx can switch between the three without a full
              page reload.
            */}
            <Route
              path="/sales"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.view">
                      <SalesStepUpGuard>
                        <SalesDashboardPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/orders"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.view">
                      <SalesStepUpGuard>
                        <SalesOrdersListPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/orders/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.create">
                      <SalesStepUpGuard>
                        <SalesOrderFormPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/orders/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.view">
                      <SalesStepUpGuard>
                        <SalesOrderDetailPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/orders/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.update">
                      <SalesStepUpGuard>
                        <SalesOrderFormPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/orders/:id/invoice"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.view">
                      <SalesStepUpGuard>
                        <SalesInvoicePage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/sales/returns"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="sale.view">
                      <SalesStepUpGuard>
                        <SalesReturnsListPage />
                      </SalesStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Purchases — list, create/edit, dashboard, and detail
                pages. Same wrapping order as every other module
                (ProtectedRoute -> DashboardLayout -> RequirePermission ->
                Page). Purchases is not in STEP_UP_PROTECTED_SCOPES, so
                no StepUpGuard layer here (matches Employees/Inventory). */}
            <Route
              path="/purchases"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.view">
                      <PurchasesListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/purchases/new"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.create">
                      <PurchaseFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/purchases/:id/edit"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.update">
                      <PurchaseFormPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/purchases/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.view">
                      <PurchaseDashboardPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/purchases/returns"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.view">
                      <PurchaseReturnsListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/purchases/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="purchase.view">
                      <PurchaseDetailPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Khata — financial ledger module. Same wrapping order as
                Purchases/Employees (ProtectedRoute -> DashboardLayout ->
                RequirePermission -> Page), not in
                STEP_UP_PROTECTED_SCOPES so no StepUpGuard layer. */}
            <Route
              path="/khata"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <KhataDashboardPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/customers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.statement">
                      <CustomerKhataPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/suppliers"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.statement">
                      <SupplierKhataPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Employee Khata lives under /employees (salary dashboard +
                per-employee detail), not /khata — see the Employees
                module routes below for /employees/salary and
                /employees/:id/khata. Khata's own tabs link out to those. */}
            <Route
              path="/khata/loans"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <LoansListPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/loans/:id"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <LoanDetailPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/payments"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <PaymentsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/adjustments"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <AdjustmentsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/transactions"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <TransactionsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/khata/receipts/:source/:paymentId"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="khata.view">
                      <PaymentReceiptPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            {/* Reports — read-only reporting/analysis layer over the
                existing ERP data (apps/reports). Same wrapping order as
                Purchases/Khata (ProtectedRoute -> DashboardLayout ->
                RequirePermission -> Page), not in
                STEP_UP_PROTECTED_SCOPES so no StepUpGuard layer. The
                Employee Report/Statement use "reports.employee.view";
                Khata/Payment Reports and Customer/Supplier Statements
                use "reports.financial.view" — both stricter than the
                base "reports.view" gate on the section itself, mirroring
                apps.reports.views' own per-endpoint permission codes
                (module brief Section 17: sensitive reports must not be
                exposed to unauthorized users). */}
            <Route
              path="/reports"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.view">
                      <BusinessOverviewPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/sales"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.view">
                      <SalesReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/purchases"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.view">
                      <PurchaseReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/inventory"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.view">
                      <InventoryReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/employees"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.employee.view">
                      <EmployeeReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/khata"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.financial.view">
                      <KhataReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/payments"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.financial.view">
                      <PaymentReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/returns-adjustments"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.view">
                      <ReturnsAdjustmentsReportPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/statements"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="reports.financial.view">
                      <StatementsPage />
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />

            {/* Settings module (Phase 1) — same shape as Customers/Sales
                (ProtectedRoute -> DashboardLayout -> RequirePermission ->
                StepUpGuard -> Page). Gated on "security.owner_settings",
                Owner-only by default (see apps.accounts.roles). */}
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <DashboardLayout>
                    <RequirePermission code="security.owner_settings">
                      <SettingsStepUpGuard>
                        <SettingsPage />
                      </SettingsStepUpGuard>
                    </RequirePermission>
                  </DashboardLayout>
                </ProtectedRoute>
              }
            />
          </Routes>
          </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}
