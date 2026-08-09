import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Search, Filter, MoreVertical, Edit2, Trash2, Eye, Archive, RefreshCw } from "lucide-react";
import { suppliersService } from "../../api/suppliersService";
import { useAuth } from "../../context/AuthContext";
import toast from "react-hot-toast";
import "./SuppliersListPage.css";

const SuppliersListPage = () => {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [showDeleted, setShowDeleted] = useState(false);

  const fetchSuppliers = async () => {
    setLoading(true);
    try {
      const params = {
        page,
        search,
        status: statusFilter !== "all" ? statusFilter : undefined,
        is_deleted: showDeleted ? true : undefined,
      };
      const response = await suppliersService.list(params);
      setSuppliers(response.data.results);
      setTotalPages(Math.ceil(response.data.count / 20)); // Assuming page size 20
    } catch (error) {
      console.error("Failed to fetch suppliers:", error);
      toast.error("Failed to load suppliers");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSuppliers();
  }, [page, search, statusFilter, showDeleted]);

  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this supplier?")) return;
    try {
      await suppliersService.delete(id);
      toast.success("Supplier deleted successfully");
      fetchSuppliers();
    } catch (error) {
      toast.error("Failed to delete supplier");
    }
  };

  const handleRestore = async (id) => {
    try {
      await suppliersService.restore(id);
      toast.success("Supplier restored successfully");
      fetchSuppliers();
    } catch (error) {
      toast.error("Failed to restore supplier");
    }
  };

  const canView = hasPermission("supplier.view");
  const canCreate = hasPermission("supplier.create");
  const canEdit = hasPermission("supplier.update");
  const canDelete = hasPermission("supplier.delete");

  if (!canView) {
    return <div className="p-8 text-center text-gray-500">You do not have permission to view suppliers.</div>;
  }

  return (
    <div className="suppliers-page">
      {/* Header */}
      <div className="suppliers-page__header">
        <div>
          <h1 className="suppliers-page__title">Suppliers</h1>
          <p className="suppliers-page__subtitle">
            {suppliers.length ?? 0} {statusFilter === "archived" ? "archived" : ""} supplier
            {suppliers.length === 1 ? "" : "s"}
          </p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={() => navigate("/suppliers/new")}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Supplier
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="suppliers-page__toolbar">
        <input
          type="text"
          placeholder="Search by name, code, or contact..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="form-input"
          style={{ maxWidth: "340px" }}
        />
        
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="form-select suppliers-page__filter"
        >
          <option value="all">All Status</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
          <option value="blocked">Blocked</option>
        </select>

        <button
          onClick={() => setShowDeleted(!showDeleted)}
          className={`btn ${showDeleted ? 'btn--danger' : 'btn--secondary'}`}
        >
          <Archive size={18} />
          {showDeleted ? "Hide Deleted" : "Show Deleted"}
        </button>
      </div>

      {/* Table */}
      <div className="suppliers-page__table-card">
        {loading ? (
          <div className="suppliers-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="suppliers-page__skeleton-row" key={index} />
            ))}
          </div>
        ) : suppliers.length === 0 ? (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <circle cx="7.2" cy="6.2" r="2.7" />
              <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">
              {search || statusFilter !== "all" ? "No matching suppliers" : "No suppliers yet"}
            </p>
            <p className="empty-state__detail">
              {search || statusFilter !== "all"
                ? "Try a different search term or clear the filters."
                : "Add your first supplier to start tracking purchases and balances."}
            </p>
          </div>
        ) : (
          <div className="suppliers-page__table-wrap">
            <table className="suppliers-page__table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Company Name</th>
                  <th>Contact</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Balance</th>
                  <th className="suppliers-page__col-actions">Actions</th>
                </tr>
              </thead>
              <tbody>
                {suppliers.map((supplier) => (
                  <tr key={supplier.id}>
                    <td className="font-mono text-sm text-blue-600">{supplier.supplier_code}</td>
                    <td>
                      <a href={`/suppliers/${supplier.id}`} className="suppliers-page__name-link">
                        {supplier.company_name}
                      </a>
                    </td>
                    <td className="suppliers-page__capitalize">
                      <div>{supplier.contact_person}</div>
                      <div className="text-sm text-gray-500">{supplier.mobile_primary}</div>
                    </td>
                    <td className="suppliers-page__capitalize">{supplier.category?.name || "Uncategorized"}</td>
                    <td>
                      <span className={`status-badge ${
                        supplier.status === 'active' ? 'status-badge--success' :
                        supplier.status === 'blocked' ? 'status-badge--danger' :
                        'status-badge--neutral'
                      }`}>
                        {supplier.status}
                      </span>
                    </td>
                    <td>${parseFloat(supplier.current_balance || 0).toLocaleString()}</td>
                    <td className="suppliers-page__col-actions">
                      <div className="suppliers-page__row-actions">
                        {canView && (
                          <button 
                            onClick={() => navigate(`/suppliers/${supplier.id}`)} 
                            className="btn btn--secondary btn--sm"
                          >
                            View
                          </button>
                        )}
                        {canEdit && !showDeleted && (
                          <button 
                            onClick={() => navigate(`/suppliers/${supplier.id}/edit`)} 
                            className="btn btn--primary btn--sm"
                          >
                            Edit
                          </button>
                        )}
                        {canDelete && !showDeleted ? (
                          <button 
                            onClick={() => handleDelete(supplier.id)} 
                            className="btn btn--danger btn--sm"
                          >
                            Delete
                          </button>
                        ) : showDeleted && (
                          <button 
                            onClick={() => handleRestore(supplier.id)} 
                            className="btn btn--success btn--sm"
                          >
                            Restore
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="pagination">
          <button
            disabled={page === 1}
            onClick={() => setPage(p => p - 1)}
            className="btn btn--secondary"
          >
            Previous
          </button>
          <span className="pagination__info">Page {page} of {totalPages}</span>
          <button
            disabled={page === totalPages}
            onClick={() => setPage(p => p + 1)}
            className="btn btn--secondary"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};

export default SuppliersListPage;