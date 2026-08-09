import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Search, Filter, MoreVertical, Edit2, Trash2, Eye, Archive, RefreshCw } from "lucide-react";
import { suppliersService } from "../../api/suppliersService";
import { useAuth } from "../../context/AuthContext";
import toast from "react-hot-toast";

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
    <div className="p-6 bg-gray-50 min-h-screen">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Suppliers</h1>
          <p className="text-gray-500 text-sm">Manage your scrap material suppliers</p>
        </div>
        {canCreate && (
          <button
            onClick={() => navigate("/suppliers/new")}
            className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition"
          >
            <Plus size={20} />
            Add Supplier
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-lg shadow mb-6 flex flex-wrap gap-4 items-center">
        <div className="relative flex-1 min-w-[300px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
          <input
            type="text"
            placeholder="Search by name, code, or contact..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
          />
        </div>
        
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-4 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 outline-none"
        >
          <option value="all">All Status</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
          <option value="blocked">Blocked</option>
        </select>

        <button
          onClick={() => setShowDeleted(!showDeleted)}
          className={`flex items-center gap-2 px-4 py-2 rounded-lg border ${showDeleted ? 'bg-red-50 border-red-200 text-red-600' : 'bg-white'}`}
        >
          <Archive size={18} />
          {showDeleted ? "Hide Deleted" : "Show Deleted"}
        </button>
      </div>

      {/* Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        {loading ? (
          <div className="p-8 text-center">Loading suppliers...</div>
        ) : suppliers.length === 0 ? (
          <div className="p-8 text-center text-gray-500">No suppliers found.</div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="text-left p-4 font-semibold text-gray-700">Code</th>
                <th className="text-left p-4 font-semibold text-gray-700">Company Name</th>
                <th className="text-left p-4 font-semibold text-gray-700">Contact</th>
                <th className="text-left p-4 font-semibold text-gray-700">Category</th>
                <th className="text-left p-4 font-semibold text-gray-700">Status</th>
                <th className="text-left p-4 font-semibold text-gray-700">Balance</th>
                <th className="text-right p-4 font-semibold text-gray-700">Actions</th>
              </tr>
            </thead>
            <tbody>
              {suppliers.map((supplier) => (
                <tr key={supplier.id} className="border-b hover:bg-gray-50">
                  <td className="p-4 font-mono text-sm text-blue-600">{supplier.supplier_code}</td>
                  <td className="p-4 font-medium text-gray-900">{supplier.company_name}</td>
                  <td className="p-4 text-gray-600">
                    <div>{supplier.contact_person}</div>
                    <div className="text-sm text-gray-500">{supplier.mobile_primary}</div>
                  </td>
                  <td className="p-4 text-gray-600">{supplier.category?.name || "Uncategorized"}</td>
                  <td className="p-4">
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                      supplier.status === 'active' ? 'bg-green-100 text-green-700' :
                      supplier.status === 'blocked' ? 'bg-red-100 text-red-700' :
                      'bg-gray-100 text-gray-700'
                    }`}>
                      {supplier.status}
                    </span>
                  </td>
                  <td className="p-4 font-medium text-gray-900">
                    ${parseFloat(supplier.current_balance || 0).toLocaleString()}
                  </td>
                  <td className="p-4 text-right">
                    <div className="flex justify-end gap-2">
                      {canView && (
                        <button onClick={() => navigate(`/suppliers/${supplier.id}`)} className="p-1 hover:bg-gray-200 rounded" title="View">
                          <Eye size={18} />
                        </button>
                      )}
                      {canEdit && !showDeleted && (
                        <button onClick={() => navigate(`/suppliers/${supplier.id}/edit`)} className="p-1 hover:bg-blue-100 text-blue-600 rounded" title="Edit">
                          <Edit2 size={18} />
                        </button>
                      )}
                      {canDelete && !showDeleted ? (
                        <button onClick={() => handleDelete(supplier.id)} className="p-1 hover:bg-red-100 text-red-600 rounded" title="Delete">
                          <Trash2 size={18} />
                        </button>
                      ) : showDeleted && (
                        <button onClick={() => handleRestore(supplier.id)} className="p-1 hover:bg-green-100 text-green-600 rounded" title="Restore">
                          <RefreshCw size={18} />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex justify-center gap-2 mt-6">
          <button
            disabled={page === 1}
            onClick={() => setPage(p => p - 1)}
            className="px-4 py-2 border rounded disabled:opacity-50 hover:bg-gray-50"
          >
            Previous
          </button>
          <span className="px-4 py-2">Page {page} of {totalPages}</span>
          <button
            disabled={page === totalPages}
            onClick={() => setPage(p => p + 1)}
            className="px-4 py-2 border rounded disabled:opacity-50 hover:bg-gray-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};

export default SuppliersListPage;