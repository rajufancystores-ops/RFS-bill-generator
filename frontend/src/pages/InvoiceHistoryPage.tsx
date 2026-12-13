import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Cloud,
  Copy,
  Download,
  Edit3,
  Eye,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { ConfirmModal } from '../components/ConfirmModal';
import { InvoicePreview } from '../components/InvoicePreview';
import { useAuth } from '../hooks/useAuth';
import { driveApi, invoicesApi } from '../services/api';
import type { Invoice, InvoiceSummary } from '../types';
import { formatINR, formatInvoiceDate, triggerBlobDownload } from '../utils/format';

export function InvoiceHistoryPage() {
  const navigate = useNavigate();
  const { user } = useAuth();

  const [invoices, setInvoices] = useState<InvoiceSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const [search, setSearch] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const [viewInvoice, setViewInvoice] = useState<Invoice | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<InvoiceSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadInvoices = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await invoicesApi.list({
        search: search.trim() || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        page_size: pageSize,
      });
      setInvoices(res.items);
      setTotal(res.total);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load invoice history');
    } finally {
      setLoading(false);
    }
  }, [search, dateFrom, dateTo, page]);

  useEffect(() => {
    const t = setTimeout(() => loadInvoices(), 200);
    return () => clearTimeout(t);
  }, [loadInvoices]);

  const handleView = async (id: number) => {
    setBusyId(id);
    try {
      const full = await invoicesApi.get(id);
      setViewInvoice(full);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load invoice details');
    } finally {
      setBusyId(null);
    }
  };

  const handlePdf = async (inv: InvoiceSummary) => {
    setBusyId(inv.id);
    try {
      const blob = await invoicesApi.downloadPdf(inv.id);
      triggerBlobDownload(blob, `${inv.invoice_number}.pdf`);
    } finally {
      setBusyId(null);
    }
  };

  const handleJpg = async (inv: InvoiceSummary) => {
    setBusyId(inv.id);
    try {
      const blob = await invoicesApi.downloadJpg(inv.id);
      triggerBlobDownload(blob, `${inv.invoice_number}.jpg`);
    } finally {
      setBusyId(null);
    }
  };

  const handleExcel = async (inv: InvoiceSummary) => {
    setBusyId(inv.id);
    try {
      const blob = await invoicesApi.downloadExcel(inv.id);
      triggerBlobDownload(blob, `${inv.invoice_number}.xlsx`);
    } finally {
      setBusyId(null);
    }
  };

  const handleDuplicate = async (inv: InvoiceSummary) => {
    setBusyId(inv.id);
    setNotice(null);
    try {
      const copy = await invoicesApi.duplicate(inv.id);
      setNotice(`Duplicated as ${copy.invoice_number}`);
      await loadInvoices();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to duplicate invoice');
    } finally {
      setBusyId(null);
    }
  };

  const handleDriveSync = async (inv: InvoiceSummary) => {
    setBusyId(inv.id);
    setError(null);
    setNotice(null);
    try {
      await driveApi.syncInvoice(inv.id);
      setNotice(`Synced ${inv.invoice_number}.pdf to Google Drive`);
      await loadInvoices();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Google Drive sync failed');
    } finally {
      setBusyId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await invoicesApi.remove(deleteTarget.id);
      setDeleteTarget(null);
      setNotice(`Deleted ${deleteTarget.invoice_number}`);
      await loadInvoices();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Delete failed');
    } finally {
      setDeleting(false);
    }
  };

  const handleBackupDownload = async () => {
    const blob = await invoicesApi.downloadBackup();
    triggerBlobDownload(blob, `RFS_Invoices_Backup_${new Date().toISOString().slice(0, 10)}.json`);
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="font-serifDisplay text-2xl font-bold text-[#1D1D1D]">Invoice History</h1>
          <p className="text-sm text-[#6B5F49]">
            Search, preview, edit, duplicate, export PDF/Excel, or sync past bills to Google Drive.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={handleBackupDownload} className="rfs-btn-outline">
            <Download className="h-4 w-4" />
            Export JSON Backup
          </button>
          <Link to="/invoices/new" className="rfs-btn-gold">
            <FilePlus2 className="h-4 w-4" />
            Create Invoice
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      {/* Search & Date Filters */}
      <div className="rfs-card grid grid-cols-1 gap-3 p-4 md:grid-cols-12">
        <div className="relative md:col-span-6">
          <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#8A7D65]" />
          <input
            type="text"
            placeholder="Search by invoice number or customer name..."
            value={search}
            onChange={(e) => {
              setPage(1);
              setSearch(e.target.value);
            }}
            className="rfs-input pl-10"
          />
        </div>
        <div className="md:col-span-3">
          <input
            type="date"
            value={dateFrom}
            onChange={(e) => {
              setPage(1);
              setDateFrom(e.target.value);
            }}
            className="rfs-input"
            aria-label="From date"
          />
        </div>
        <div className="md:col-span-3">
          <input
            type="date"
            value={dateTo}
            onChange={(e) => {
              setPage(1);
              setDateTo(e.target.value);
            }}
            className="rfs-input"
            aria-label="To date"
          />
        </div>
      </div>

      {/* Mobile & Tablet Cards */}
      <div className="space-y-3 md:hidden">
        {loading ? (
          <div className="rfs-card p-6 text-center text-sm text-[#6B5F49]">
            Loading bills...
          </div>
        ) : invoices.length === 0 ? (
          <div className="rfs-card p-6 text-center text-sm text-[#6B5F49]">
            No bills found matching your filters.
          </div>
        ) : (
          invoices.map((inv) => (
            <div key={inv.id} className="rfs-card space-y-3 p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 font-bold text-[#1D1D1D]">
                    <span>{inv.invoice_number}</span>
                    <span className="rounded bg-[#F9F1DF] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#8E6D20]">
                      {inv.document_type || 'ESTIMATION'}
                    </span>
                    {inv.drive_file_id && (
                      <Cloud className="h-3.5 w-3.5 text-emerald-600" />
                    )}
                  </div>
                  <div className="mt-1 text-sm font-semibold text-[#1D1D1D]">
                    {inv.receiver_name}
                  </div>
                  <div className="text-xs text-[#6B5F49]">
                    {formatInvoiceDate(inv.invoice_date)} • {inv.item_count} items
                  </div>
                </div>
                <div className="text-right font-bold text-[#1D1D1D]">
                  {formatINR(inv.grand_total, true)}
                </div>
              </div>

              <div className="grid grid-cols-4 gap-1.5 border-t border-[#ECE0C8] pt-2.5">
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => handleView(inv.id)}
                  className="flex items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-2 text-xs font-semibold"
                >
                  <Eye className="h-3.5 w-3.5" /> View
                </button>
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => handlePdf(inv)}
                  className="flex items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-2 text-xs font-semibold"
                >
                  <FileText className="h-3.5 w-3.5" /> PDF
                </button>
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => handleJpg(inv)}
                  className="flex items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-2 text-xs font-semibold"
                >
                  <ImageIcon className="h-3.5 w-3.5" /> JPG
                </button>
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => handleExcel(inv)}
                  className="flex items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-2 text-xs font-semibold"
                >
                  <FileSpreadsheet className="h-3.5 w-3.5" /> XLS
                </button>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {user?.google_drive_connected && (
                  <button
                    type="button"
                    disabled={busyId === inv.id}
                    onClick={() => handleDriveSync(inv)}
                    className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 py-1.5 text-xs font-semibold text-emerald-700"
                  >
                    <Cloud className="h-3.5 w-3.5" /> Drive
                  </button>
                )}
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => navigate(`/invoices/${inv.id}/edit`)}
                  className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-1.5 text-xs font-semibold"
                >
                  <Edit3 className="h-3.5 w-3.5" /> Edit
                </button>
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => handleDuplicate(inv)}
                  className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-[#D4C3A1] bg-white py-1.5 text-xs font-semibold"
                >
                  <Copy className="h-3.5 w-3.5" /> Copy
                </button>
                <button
                  type="button"
                  disabled={busyId === inv.id}
                  onClick={() => setDeleteTarget(inv)}
                  className="flex items-center justify-center rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-semibold text-red-700"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Desktop Table */}
      <div className="rfs-card hidden overflow-hidden md:block">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] text-left text-sm">
            <thead className="bg-[#F9F1DF] text-xs uppercase text-[#6B5F49]">
              <tr>
                <th className="px-4 py-3">Invoice No</th>
                <th className="px-4 py-3">Invoice Date</th>
                <th className="px-4 py-3">Customer (To)</th>
                <th className="px-4 py-3 text-center">Products</th>
                <th className="px-4 py-3 text-right">Total Amount</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECE0C8]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-[#6B5F49]">
                    Loading invoices...
                  </td>
                </tr>
              ) : invoices.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-[#6B5F49]">
                    No invoices found matching your filters.
                  </td>
                </tr>
              ) : (
                invoices.map((inv) => (
                  <tr key={inv.id} className="hover:bg-[#F9F1DF]/45">
                    <td className="px-4 py-3 font-bold text-[#1D1D1D]">
                      <div className="flex items-center gap-1.5">
                        <span>{inv.invoice_number}</span>
                        {inv.document_type && inv.document_type !== 'INVOICE' && (
                          <span className="rounded bg-[#F9F1DF] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#8E6D20]">
                            {inv.document_type}
                          </span>
                        )}
                        {inv.drive_file_id && (
                          <span title="Saved in Google Drive">
                            <Cloud className="h-3.5 w-3.5 text-emerald-600" />
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-[#52493A]">
                      {formatInvoiceDate(inv.invoice_date)}
                    </td>
                    <td className="px-4 py-3 font-semibold text-[#1D1D1D]">
                      {inv.receiver_name}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span className="rounded-full bg-[#EFE6D2] px-2.5 py-0.5 text-xs font-semibold text-[#5C503C]">
                        {inv.item_count}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-bold text-[#1D1D1D]">
                      {formatINR(inv.grand_total, true)}
                    </td>
                    <td className="px-4 py-3 text-xs text-[#6B5F49]">
                      {new Date(inv.created_at).toLocaleDateString('en-IN')}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex flex-wrap justify-end gap-1.5">
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => handleView(inv.id)}
                          title="View Invoice"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => handlePdf(inv)}
                          title="Download PDF"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <FileText className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => handleJpg(inv)}
                          title="Save as JPG"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <ImageIcon className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => handleExcel(inv)}
                          title="Export Excel"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <FileSpreadsheet className="h-4 w-4" />
                        </button>
                        {user?.google_drive_connected && (
                          <button
                            type="button"
                            disabled={busyId === inv.id}
                            onClick={() => handleDriveSync(inv)}
                            title="Save to Google Drive"
                            className="rounded-lg border border-emerald-200 bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100"
                          >
                            <Cloud className="h-4 w-4" />
                          </button>
                        )}
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => navigate(`/invoices/${inv.id}/edit`)}
                          title="Edit Invoice"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <Edit3 className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => handleDuplicate(inv)}
                          title="Duplicate Invoice"
                          className="rounded-lg border border-[#D4C3A1] bg-white p-1.5 hover:border-[#C99E38]"
                        >
                          <Copy className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          disabled={busyId === inv.id}
                          onClick={() => setDeleteTarget(inv)}
                          title="Delete Invoice"
                          className="rounded-lg border border-red-200 bg-white p-1.5 text-red-700 hover:bg-red-50"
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

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-[#ECE0C8] px-4 py-3 text-xs text-[#6B5F49]">
          <div>
            Showing page {page} of {totalPages} ({total} total invoices)
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="rfs-btn-outline !px-3 !py-1.5 !text-xs"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="rfs-btn-outline !px-3 !py-1.5 !text-xs"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* View Invoice Modal */}
      {viewInvoice && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="max-h-[95vh] w-full max-w-6xl overflow-y-auto rounded-2xl border border-[#C99E38] bg-[#F6F1E6] p-4 sm:p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-serifDisplay text-xl font-bold text-[#1D1D1D]">
                {viewInvoice.invoice_number} — {viewInvoice.receiver_name}
              </h3>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() =>
                    invoicesApi
                      .downloadPdf(viewInvoice.id)
                      .then((b) => triggerBlobDownload(b, `${viewInvoice.invoice_number}.pdf`))
                  }
                  className="rfs-btn-dark !py-2 !text-xs"
                >
                  <FileText className="h-4 w-4" />
                  PDF
                </button>
                <button
                  type="button"
                  onClick={() =>
                    invoicesApi
                      .downloadJpg(viewInvoice.id)
                      .then((b) => triggerBlobDownload(b, `${viewInvoice.invoice_number}.jpg`))
                  }
                  className="rfs-btn-outline !py-2 !text-xs"
                >
                  <ImageIcon className="h-4 w-4" />
                  JPG
                </button>
                <button
                  type="button"
                  onClick={() =>
                    invoicesApi
                      .downloadExcel(viewInvoice.id)
                      .then((b) => triggerBlobDownload(b, `${viewInvoice.invoice_number}.xlsx`))
                  }
                  className="rfs-btn-outline !py-2 !text-xs"
                >
                  <FileSpreadsheet className="h-4 w-4" />
                  Excel
                </button>
                <button
                  type="button"
                  onClick={() => setViewInvoice(null)}
                  className="rounded-xl border border-[#D4C3A1] bg-white p-2 text-[#1D1D1D]"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>
            <InvoicePreview
              documentType={viewInvoice.document_type}
              invoiceDate={viewInvoice.invoice_date}
              receiverName={viewInvoice.receiver_name}
              senderName={viewInvoice.sender_name}
              freightLabel={viewInvoice.freight_label}
              freight={viewInvoice.freight}
              items={viewInvoice.items}
            />
          </div>
        </div>
      )}

      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete Invoice"
        message={`Permanently delete invoice ${deleteTarget?.invoice_number} (${deleteTarget?.receiver_name})? This cannot be undone.`}
        busy={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
