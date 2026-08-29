import { useNavigate } from "react-router-dom";
import { useAuth } from "../../../context/AuthContext.jsx";
import { quickActionIcons } from "./quickActionIcons.jsx";
import "./QuickActions.css";

/**
 * Integration phase: every module/route these point at now exists (see
 * App.jsx) — the earlier "these pages don't exist yet" placeholder
 * comment is stale. Each action navigates to the real form/page and is
 * gated on the same permission code the target route itself requires
 * (RequirePermission in App.jsx), so a button never leads to a page the
 * signed-in user would immediately be blocked from.
 */
const QUICK_ACTIONS = [
  { id: "new-sale", label: "New Sale", icon: "sales", to: "/sales/orders/new", permission: "sale.create" },
  { id: "new-purchase", label: "New Purchase", icon: "purchases", to: "/purchases/new", permission: "purchase.create" },
  { id: "add-customer", label: "Add Customer", icon: "customers", to: "/customers/new", permission: "customer.create" },
  { id: "add-supplier", label: "Add Supplier", icon: "suppliers", to: "/suppliers/new", permission: "supplier.create" },
  { id: "record-payment", label: "Record Payment", icon: "payment", to: "/khata/payments", permission: "khata.view" },
  { id: "inventory-adjustment", label: "Inventory Adjustment", icon: "adjustment", to: "/inventory/stock", permission: "inventory.view" },
];

export default function QuickActions() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();

  const visibleActions = QUICK_ACTIONS.filter((action) => hasPermission(action.permission));

  if (visibleActions.length === 0) return null;

  return (
    <section className="quick-actions" aria-label="Quick actions">
      <h2 className="dashboard-section__title">Quick Actions</h2>
      <div className="quick-actions__grid">
        {visibleActions.map((action) => (
          <button
            key={action.id}
            type="button"
            className="quick-actions__item"
            onClick={() => navigate(action.to)}
          >
            <span className="quick-actions__icon" aria-hidden="true">
              {quickActionIcons[action.icon]}
            </span>
            <span className="quick-actions__label">{action.label}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
