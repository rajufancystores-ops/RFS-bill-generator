import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Cloud,
  FilePlus2,
  FileSpreadsheet,
  FileText,
  History,
  IndianRupee,
  Package,
  ReceiptText,
  Users,
} from 'lucide-react';
import { dashboardApi, invoicesApi } from '../services/api';
import type { DashboardSummary } from '../types';
import { formatINR, formatInvoiceDate, triggerBlobDownload } from '../utils/format';

export function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  useEffect(() => {
    dashboardApi
      .summary()
      .then(setSummary)
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load dashboard'))
      .finally(() => setLoading(false));
  }, []);

  const handleDownloadPdf = async (id: number, invoiceNumber: string) => {
    setBusyId(id);
    try {
      const blob = await invoicesApi.downloadPdf(id);
      triggerBlobDownload(blob, `${invoiceNumber}.pdf`);
    } finally {
      setBusyId(null);
    }
  };

  const handleDownloadJpg = async (id: number, invoiceNumber: string) => {
    setBusyId(id);
    try {
      const blob = await invoicesApi.downloadJpg(id);
      triggerBlobDownload(blob, `${invoiceNumber}.jpg`);
    } finally {
      setBusyId(null);
    }
  };

  const handleDownloadExcel = async (id: number, invoiceNumber: string) => {
    setBusyId(id);
    try {
      const blob = await invoicesApi.downloadExcel(id);
      triggerBlobDownload(blob, `${invoiceNumber}.xlsx`);
    } finally {
      setBusyId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-[#6B5F49]">
        Loading Raju Fancy Stores dashboard...
      </div>
    );
  }

  if (error || !summary) {
    return (
      <div className="rfs-card p-6 text-sm text-red-700">
        {error || 'Unable to load dashboard summary.'}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero Banner & Quick Actions */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-[#C99E38]/40 bg-[#1D1D1D] p-6 text-white shadow-md md:flex-row md:items-center">
        <div>
          <span className="inline-block rounded-full border border-[#C99E38]/50 bg-[#C99E38]/15 px-3 py-0.5 text-[11px] font-semibold tracking-widest text-[#E3C778]">
            RAJU FANCY STORES • DAILY BILLING
          </span>
          <h1 className="mt-2 font-serifDisplay text-2xl font-bold sm:text-3xl">
            Welcome to RFS Invoice Suite
          </h1>
          <p className="mt-1 text-sm text-stone-300">
            Generate A4 invoices, export authentic PDF &amp; Excel files, and sync bills directly to Google Drive.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:flex sm:flex-wrap sm:gap-3">
          <Link to="/invoices/new" className="rfs-btn-gold w-full px-5 py-3 text-base sm:w-auto">
            <FilePlus2 className="h-5 w-5" />
            Create New Estimation
          </Link>
          <Link
            to="/invoices"
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-3 text-sm font-semibold text-white transition hover:bg-white/15 sm:w-auto"
          >
            <History className="h-4 w-4" />
            Bill History
          </Link>
          <Link
            to="/products"
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-3 text-sm font-semibold text-white transition hover:bg-white/15 sm:w-auto"
          >
            <Package className="h-4 w-4" />
            Products ({summary.total_products})
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        <div className="rfs-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#7A6B52]">
              Total Invoices
            </span>
            <ReceiptText className="h-5 w-5 text-[#C99E38]" />
          </div>
          <div className="mt-2 font-serifDisplay text-3xl font-bold text-[#1D1D1D]">
            {summary.total_invoices}
          </div>
          <div className="mt-1 text-xs text-[#6B5F49]">All stored invoices</div>
        </div>

        <div className="rfs-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#7A6B52]">
              Total Sales
            </span>
            <IndianRupee className="h-5 w-5 text-[#C99E38]" />
          </div>
          <div className="mt-2 font-serifDisplay text-3xl font-bold text-[#1D1D1D]">
            {formatINR(summary.total_sales)}
          </div>
          <div className="mt-1 text-xs text-[#6B5F49]">Cumulative billed value</div>
        </div>

        <div className="rfs-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#7A6B52]">
              Today&apos;s Invoices
            </span>
            <FileText className="h-5 w-5 text-[#C99E38]" />
          </div>
          <div className="mt-2 font-serifDisplay text-3xl font-bold text-[#1D1D1D]">
            {summary.today_invoices}
          </div>
          <div className="mt-1 text-xs text-[#6B5F49]">Billed today</div>
        </div>

        <div className="rfs-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#7A6B52]">
              Today&apos;s Sales
            </span>
            <IndianRupee className="h-5 w-5 text-[#C99E38]" />
          </div>
          <div className="mt-2 font-serifDisplay text-3xl font-bold text-[#1D1D1D]">
            {formatINR(summary.today_sales)}
          </div>
          <div className="mt-1 text-xs text-[#6B5F49]">Today&apos;s revenue</div>
        </div>
      </div>

      {/* Recent Invoices & Recent Customers */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rfs-card overflow-hidden lg:col-span-2">
          <div className="flex items-center justify-between border-b border-[#DFD2B8] px-5 py-4">
            <h2 className="font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              Latest Invoices
            </h2>
            <Link to="/invoices" className="text-xs font-semibold text-[#9D7824] hover:underline">
              View All →
            </Link>
          </div>
          {/* Mobile Cards */}
          <div className="divide-y divide-[#ECE0C8] md:hidden">
            {summary.recent_invoices.length === 0 ? (
              <div className="px-4 py-8 text-center text-sm text-[#7A6B52]">
                No bills yet. Click &ldquo;Create New Estimation&rdquo; to generate your first bill.
              </div>
            ) : (
              summary.recent_invoices.map((inv) => (
                <div key={inv.id} className="space-y-2 p-4">
                  <div className="flex items-center justify-between gap-2">
                    <Link
                      to={`/invoices/${inv.id}/edit`}
                      className="font-bold text-[#1D1D1D] hover:text-[#9D7824]"
                    >
                      {inv.invoice_number}
                    </Link>
                    <span className="font-bold text-[#1D1D1D]">
                      {formatINR(inv.grand_total, true)}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs text-[#6B5F49]">
                    <span>{inv.receiver_name}</span>
                    <span>{formatInvoiceDate(inv.invoice_date)}</span>
                  </div>
                  <div className="flex gap-2 pt-1">
                    <button
                      type="button"
                      disabled={busyId === inv.id}
                      onClick={() => handleDownloadPdf(inv.id, inv.invoice_number)}
                      className="flex-1 rounded-lg border border-[#D4C3A1] bg-white py-1.5 text-xs font-semibold text-[#1D1D1D]"
                    >
                      PDF
                    </button>
                    <button
                      type="button"
                      disabled={busyId === inv.id}
                      onClick={() => handleDownloadJpg(inv.id, inv.invoice_number)}
                      className="flex-1 rounded-lg border border-[#D4C3A1] bg-white py-1.5 text-xs font-semibold text-[#1D1D1D]"
                    >
                      JPG
                    </button>
                    <button
                      type="button"
                      disabled={busyId === inv.id}
                      onClick={() => handleDownloadExcel(inv.id, inv.invoice_number)}
                      className="flex-1 rounded-lg border border-[#D4C3A1] bg-white py-1.5 text-xs font-semibold text-[#1D1D1D]"
                    >
                      Excel
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="hidden overflow-x-auto md:block">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F9F1DF] text-xs uppercase text-[#6B5F49]">
                <tr>
                  <th className="px-4 py-3">Invoice #</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Customer (To)</th>
                  <th className="px-4 py-3 text-right">Total</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECE0C8]">
                {summary.recent_invoices.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-[#7A6B52]">
                      No invoices yet. Click &ldquo;Create New Invoice&rdquo; to generate your first bill.
                    </td>
                  </tr>
                ) : (
                  summary.recent_invoices.map((inv) => (
                    <tr key={inv.id} className="hover:bg-[#F9F1DF]/50">
                      <td className="px-4 py-3 font-semibold text-[#1D1D1D]">
                        <div className="flex items-center gap-1.5">
                          <Link
                            to={`/invoices/${inv.id}/edit`}
                            className="hover:text-[#9D7824] hover:underline"
                          >
                            {inv.invoice_number}
                          </Link>
                          {inv.drive_file_id && (
                            <span title="Synced to Google Drive">
                              <Cloud className="h-3.5 w-3.5 text-emerald-600" />
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-[#52493A]">
                        {formatInvoiceDate(inv.invoice_date)}
                      </td>
                      <td className="px-4 py-3 font-medium text-[#1D1D1D]">
                        {inv.receiver_name}
                      </td>
                      <td className="px-4 py-3 text-right font-bold text-[#1D1D1D]">
                        {formatINR(inv.grand_total, true)}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex gap-1.5">
                          <button
                            type="button"
                            disabled={busyId === inv.id}
                            onClick={() => handleDownloadPdf(inv.id, inv.invoice_number)}
                            className="rounded-lg border border-[#D4C3A1] bg-white px-2.5 py-1 text-xs font-semibold text-[#1D1D1D] hover:border-[#C99E38]"
                          >
                            PDF
                          </button>
                          <button
                            type="button"
                            disabled={busyId === inv.id}
                            onClick={() => handleDownloadJpg(inv.id, inv.invoice_number)}
                            className="rounded-lg border border-[#D4C3A1] bg-white px-2.5 py-1 text-xs font-semibold text-[#1D1D1D] hover:border-[#C99E38]"
                          >
                            JPG
                          </button>
                          <button
                            type="button"
                            disabled={busyId === inv.id}
                            onClick={() => handleDownloadExcel(inv.id, inv.invoice_number)}
                            className="rounded-lg border border-[#D4C3A1] bg-white px-2.5 py-1 text-xs font-semibold text-[#1D1D1D] hover:border-[#C99E38]"
                          >
                            <FileSpreadsheet className="inline h-3.5 w-3.5" />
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

        <div className="rfs-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#DFD2B8] px-5 py-4">
            <h2 className="font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              Recent Customers
            </h2>
            <Users className="h-4 w-4 text-[#C99E38]" />
          </div>
          <div className="divide-y divide-[#ECE0C8]">
            {summary.recent_customers.length === 0 ? (
              <div className="px-5 py-8 text-center text-sm text-[#7A6B52]">
                Customers will appear here after creating invoices.
              </div>
            ) : (
              summary.recent_customers.map((c) => (
                <div key={c.receiver_name} className="flex items-center justify-between px-5 py-3.5">
                  <div>
                    <div className="font-semibold text-[#1D1D1D]">{c.receiver_name}</div>
                    <div className="text-xs text-[#6B5F49]">
                      {c.invoice_count} {c.invoice_count === 1 ? 'bill' : 'bills'} • Last:{' '}
                      {formatInvoiceDate(c.last_invoice_date)}
                    </div>
                  </div>
                  <div className="text-sm font-bold text-[#9D7824]">{formatINR(c.total_spent)}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
