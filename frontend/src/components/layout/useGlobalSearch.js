import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "../../context/AuthContext.jsx";
import { listCustomers } from "../../api/customersService.js";
import { listSuppliers } from "../../api/suppliersService.js";
import { listItems } from "../../api/inventoryService.js";
import { listSalesOrders } from "../../api/salesService.js";
import { listPurchases } from "../../api/purchasesService.js";
import { listEmployees } from "../../api/employeesService.js";

/**
 * Fans a single query out to every module's own `search` param — the
 * exact same server-side search each module's own list page already
 * uses (listCustomers/listSuppliers/listItems/listSalesOrders/
 * listPurchases/listEmployees all accept { search }), just called
 * across six endpoints at once instead of one. No new backend endpoint,
 * no data duplicated/cached beyond this one in-flight request.
 *
 * Permission-gated the same way useDashboardData already gates its own
 * section fetches: a user without e.g. `sale.view` simply never issues
 * that request, and their query still resolves cleanly for whatever
 * they *can* see (Promise.allSettled).
 */
export function useGlobalSearch() {
  const { hasPermission } = useAuth();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const requestId = useRef(0);

  const run = useCallback(
    async (term) => {
      const trimmed = term.trim();
      if (trimmed.length < 2) {
        setResults(null);
        setIsLoading(false);
        return;
      }

      const thisRequest = ++requestId.current;
      setIsLoading(true);

      const canCustomers = hasPermission("customer.view");
      const canSuppliers = hasPermission("supplier.view");
      const canInventory = hasPermission("inventory.view");
      const canSales = hasPermission("sale.view");
      const canPurchases = hasPermission("purchase.view");
      const canEmployees = hasPermission("employee.view");

      const params = { search: trimmed, page_size: 5 };

      const [customers, suppliers, items, sales, purchases, employees] = await Promise.allSettled([
        canCustomers ? listCustomers(params) : Promise.resolve(null),
        canSuppliers ? listSuppliers(params) : Promise.resolve(null),
        canInventory ? listItems(params) : Promise.resolve(null),
        canSales ? listSalesOrders(params) : Promise.resolve(null),
        canPurchases ? listPurchases(params) : Promise.resolve(null),
        canEmployees ? listEmployees(params) : Promise.resolve(null),
      ]);

      if (thisRequest !== requestId.current) return; // a newer keystroke already superseded this one

      const settled = (r) => (r.status === "fulfilled" ? r.value : null);

      const sections = [
        {
          key: "customers",
          label: "Customers",
          path: "/customers",
          items: (settled(customers)?.results || []).map((c) => ({
            id: c.id,
            title: c.name,
            subtitle: c.customer_code,
            to: `/customers/${c.id}`,
          })),
        },
        {
          key: "suppliers",
          label: "Suppliers",
          path: "/suppliers",
          items: (settled(suppliers)?.results || []).map((s) => ({
            id: s.id,
            title: s.company_name,
            subtitle: s.supplier_code,
            to: `/suppliers/${s.id}`,
          })),
        },
        {
          key: "items",
          label: "Inventory",
          path: "/inventory",
          items: (settled(items)?.results || []).map((i) => ({
            id: i.id,
            title: i.name,
            subtitle: i.item_code,
            to: `/inventory/items/${i.id}`,
          })),
        },
        {
          key: "sales",
          label: "Sales",
          path: "/sales",
          items: (settled(sales)?.results || []).map((s) => ({
            id: s.id,
            title: s.sale_number,
            subtitle: s.customer_name,
            to: `/sales/orders/${s.id}`,
          })),
        },
        {
          key: "purchases",
          label: "Purchases",
          path: "/purchases",
          items: (settled(purchases)?.results || []).map((p) => ({
            id: p.id,
            title: p.purchase_number,
            subtitle: p.supplier_name,
            to: `/purchases/${p.id}`,
          })),
        },
        {
          key: "employees",
          label: "Employees",
          path: "/employees",
          items: (settled(employees)?.results || []).map((e) => ({
            id: e.id,
            title: e.full_name,
            subtitle: e.employee_code,
            to: `/employees/${e.id}`,
          })),
        },
      ].filter((section) => section.items.length > 0);

      setResults(sections);
      setIsLoading(false);
    },
    [hasPermission]
  );

  useEffect(() => {
    const timer = setTimeout(() => run(query), 300);
    return () => clearTimeout(timer);
  }, [query, run]);

  const hasQuery = query.trim().length >= 2;
  const hasResults = Boolean(results && results.length > 0);

  return { query, setQuery, results, isLoading, hasQuery, hasResults };
}
