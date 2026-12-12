import React, { useCallback, useEffect, useState } from 'react';
import { Check, Edit3, PackagePlus, Search, Trash2, X } from 'lucide-react';
import { ConfirmModal } from '../components/ConfirmModal';
import { productsApi } from '../services/api';
import type { Product } from '../types';
import { formatINR } from '../utils/format';

export function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Add / Edit form state
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [name, setName] = useState('');
  const [defaultPrice, setDefaultPrice] = useState('');
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  // Delete confirmation
  const [deleteTarget, setDeleteTarget] = useState<Product | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadProducts = useCallback(async (q?: string) => {
    setLoading(true);
    try {
      const res = await productsApi.list(q);
      setProducts(res.items);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load products');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const t = setTimeout(() => loadProducts(search), 200);
    return () => clearTimeout(t);
  }, [search, loadProducts]);

  const resetForm = () => {
    setEditingProduct(null);
    setName('');
    setDefaultPrice('');
    setIsActive(true);
    setError(null);
  };

  const startEdit = (p: Product) => {
    setEditingProduct(p);
    setName(p.name);
    setDefaultPrice(String(p.default_price));
    setIsActive(p.is_active);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const priceNum = Number(defaultPrice);
    if (!name.trim() || !Number.isFinite(priceNum) || priceNum < 0) {
      setError('Please enter a valid product name and non-negative price.');
      return;
    }

    setSaving(true);
    try {
      if (editingProduct) {
        await productsApi.update(editingProduct.id, {
          name: name.trim(),
          default_price: priceNum,
          is_active: isActive,
        });
      } else {
        await productsApi.create({
          name: name.trim(),
          default_price: priceNum,
          is_active: isActive,
        });
      }
      resetForm();
      await loadProducts(search);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not save product');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (p: Product) => {
    try {
      await productsApi.update(p.id, { is_active: !p.is_active });
      await loadProducts(search);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not update product status');
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await productsApi.remove(deleteTarget.id);
      setDeleteTarget(null);
      await loadProducts(search);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not delete product');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-serifDisplay text-2xl font-bold text-[#1D1D1D]">
            Product Catalogue
          </h1>
          <p className="text-sm text-[#6B5F49]">
            Manage saved RFS items and default wholesale/retail prices. Changes never alter past invoices.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Add / Edit Form */}
        <form onSubmit={handleSubmit} className="rfs-card h-fit space-y-4 p-5">
          <div className="flex items-center justify-between border-b border-[#ECE0C8] pb-3">
            <h2 className="flex items-center gap-2 font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              <PackagePlus className="h-5 w-5 text-[#C99E38]" />
              {editingProduct ? 'Edit Product' : 'Add New Product'}
            </h2>
            {editingProduct && (
              <button
                type="button"
                onClick={resetForm}
                className="rounded-lg p-1 text-[#6B5F49] hover:bg-[#EFE6D2]"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Product Name *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Liza Locks-50MM"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rfs-input"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Default Selling Price (₹) *
            </label>
            <input
              type="number"
              step="0.01"
              min="0"
              required
              placeholder="0.00"
              value={defaultPrice}
              onChange={(e) => setDefaultPrice(e.target.value)}
              className="rfs-input"
            />
          </div>

          <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-[#1D1D1D]">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
              className="h-4 w-4 rounded border-[#C9B691] text-[#C99E38] focus:ring-[#C99E38]"
            />
            Active in invoice picker
          </label>

          <div className="flex gap-2 pt-2">
            <button type="submit" disabled={saving} className="rfs-btn-gold flex-1">
              {saving ? 'Saving...' : editingProduct ? 'Update Product' : 'Save Product'}
            </button>
            {editingProduct && (
              <button type="button" onClick={resetForm} className="rfs-btn-outline">
                Cancel
              </button>
            )}
          </div>
        </form>

        {/* Products Table */}
        <div className="rfs-card overflow-hidden lg:col-span-2">
          <div className="flex flex-col justify-between gap-3 border-b border-[#DFD2B8] p-4 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#8A7D65]" />
              <input
                type="text"
                placeholder="Search products by name..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="rfs-input pl-10"
              />
            </div>
            <div className="text-xs font-semibold text-[#6B5F49]">
              {products.length} {products.length === 1 ? 'product' : 'products'}
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F9F1DF] text-xs uppercase text-[#6B5F49]">
                <tr>
                  <th className="px-4 py-3">Product Name</th>
                  <th className="px-4 py-3 text-right">Default Price</th>
                  <th className="px-4 py-3 text-center">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECE0C8]">
                {loading ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-[#6B5F49]">
                      Loading products...
                    </td>
                  </tr>
                ) : products.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-8 text-center text-[#6B5F49]">
                      No matching products found.
                    </td>
                  </tr>
                ) : (
                  products.map((p) => (
                    <tr key={p.id} className="hover:bg-[#F9F1DF]/40">
                      <td className="px-4 py-3 font-semibold text-[#1D1D1D]">{p.name}</td>
                      <td className="px-4 py-3 text-right font-bold text-[#1D1D1D]">
                        {formatINR(p.default_price)}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <button
                          type="button"
                          onClick={() => handleToggleActive(p)}
                          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                            p.is_active
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-stone-200 text-stone-700'
                          }`}
                        >
                          {p.is_active ? (
                            <>
                              <Check className="h-3 w-3" /> Active
                            </>
                          ) : (
                            'Inactive'
                          )}
                        </button>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex gap-2">
                          <button
                            type="button"
                            onClick={() => startEdit(p)}
                            className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 text-[#1D1D1D] hover:border-[#C99E38]"
                            title="Edit product"
                          >
                            <Edit3 className="h-4 w-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => setDeleteTarget(p)}
                            className="rounded-lg border border-red-200 bg-white p-1.5 text-red-700 hover:bg-red-50"
                            title="Delete product"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete Product"
        message={`Are you sure you want to delete "${deleteTarget?.name}" from the product catalogue? Existing invoices will retain their historical item names and prices.`}
        busy={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
