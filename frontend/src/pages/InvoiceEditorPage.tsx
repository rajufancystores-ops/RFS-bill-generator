import { useCallback, useEffect, useMemo, useState } from 'react';
import { useFieldArray, useForm } from 'react-hook-form';
import { useNavigate, useParams } from 'react-router-dom';
import {
  CheckCircle2,
  Cloud,
  Eye,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Plus,
  RotateCcw,
  Save,
  Search,
  Trash2,
  X,
} from 'lucide-react';
import { InvoicePreview } from '../components/InvoicePreview';
import { useAuth } from '../hooks/useAuth';
import { driveApi, invoicesApi, productsApi } from '../services/api';
import type { Product } from '../types';
import {
  formatINR,
  roundMoney,
  todayIsoDate,
  toNumber,
  triggerBlobDownload,
} from '../utils/format';

interface FormItemRow {
  product_id: number | null;
  item_name: string;
  quantity: string;
  unit_price: string;
}

interface InvoiceFormValues {
  invoice_number: string;
  document_type: string;
  invoice_date: string;
  receiver_name: string;
  sender_name: string;
  freight_label: string;
  freight: string;
  items: FormItemRow[];
}

const EMPTY_ROW: FormItemRow = {
  product_id: null,
  item_name: '',
  quantity: '1',
  unit_price: '0',
};

export function InvoiceEditorPage() {
  const { id } = useParams<{ id: string }>();
  const isEditing = Boolean(id);
  const navigate = useNavigate();
  const { user } = useAuth();

  const [savedInvoiceId, setSavedInvoiceId] = useState<number | null>(id ? Number(id) : null);
  const [products, setProducts] = useState<Product[]>([]);
  const [activeRowPicker, setActiveRowPicker] = useState<number | null>(null);
  const [pickerQuery, setPickerQuery] = useState('');
  const [rowsToAdd, setRowsToAdd] = useState<string>('1');

  const [loading, setLoading] = useState<boolean>(true);
  const [saving, setSaving] = useState<boolean>(false);
  const [exporting, setExporting] = useState<'pdf' | 'jpg' | 'excel' | 'drive' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [previewModalOpen, setPreviewModalOpen] = useState(false);

  const {
    register,
    control,
    handleSubmit,
    reset,
    watch,
    setValue,
    getValues,
  } = useForm<InvoiceFormValues>({
    defaultValues: {
      invoice_number: '',
      document_type: 'ESTIMATION',
      invoice_date: todayIsoDate(),
      receiver_name: '',
      sender_name: 'Raju Fancy Stores',
      freight_label: 'Freight',
      freight: '0',
      items: [{ ...EMPTY_ROW }],
    },
  });

  const { fields, append, remove } = useFieldArray({
    control,
    name: 'items',
  });

  const watched = watch();

  const loadInitialData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const prodRes = await productsApi.list(undefined, true);
      setProducts(prodRes.items);

      if (id) {
        const inv = await invoicesApi.get(Number(id));
        setSavedInvoiceId(inv.id);
        reset({
          invoice_number: inv.invoice_number,
          document_type: inv.document_type || 'ESTIMATION',
          invoice_date: inv.invoice_date,
          receiver_name: inv.receiver_name,
          sender_name: inv.sender_name,
          freight_label: inv.freight_label || 'Freight',
          freight: String(inv.freight),
          items: inv.items.map((it) => ({
            product_id: it.product_id,
            item_name: it.item_name,
            quantity: String(it.quantity),
            unit_price: String(it.unit_price),
          })),
        });
      } else {
        setSavedInvoiceId(null);
        const nextNum = await invoicesApi.nextNumber(todayIsoDate());
        reset({
          invoice_number: nextNum,
          document_type: 'ESTIMATION',
          invoice_date: todayIsoDate(),
          receiver_name: '',
          sender_name: 'Raju Fancy Stores',
          freight_label: 'Freight',
          freight: '0',
          items: [{ ...EMPTY_ROW }],
        });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load invoice data');
    } finally {
      setLoading(false);
    }
  }, [id, reset]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const filteredPickerProducts = useMemo(() => {
    const q = pickerQuery.trim().toLowerCase();
    if (!q) return products;
    return products.filter((p) => p.name.toLowerCase().includes(q));
  }, [products, pickerQuery]);

  const subtotal = useMemo(() => {
    return (watched.items || []).reduce((sum, row) => {
      const amt = roundMoney(toNumber(row.quantity) * toNumber(row.unit_price));
      return roundMoney(sum + amt);
    }, 0);
  }, [watched.items]);

  const freightVal = roundMoney(toNumber(watched.freight));
  const grandTotal = roundMoney(subtotal + freightVal);

  const handleBulkAddRows = () => {
    const parsed = Math.floor(Number(rowsToAdd));
    const count = Number.isFinite(parsed) && parsed > 0 ? Math.min(parsed, 200) : 1;
    const batch = Array.from({ length: count }, () => ({ ...EMPTY_ROW }));
    append(batch);
  };

  const selectCatalogProduct = (rowIdx: number, product: Product) => {
    setValue(`items.${rowIdx}.product_id`, product.id, { shouldDirty: true });
    setValue(`items.${rowIdx}.item_name`, product.name, { shouldDirty: true });
    setValue(`items.${rowIdx}.unit_price`, String(product.default_price), { shouldDirty: true });
    setActiveRowPicker(null);
    setPickerQuery('');
  };

  const buildPayload = (values: InvoiceFormValues) => {
    const cleanedItems = values.items.map((row) => ({
      product_id: row.product_id,
      item_name: row.item_name.trim(),
      quantity: toNumber(row.quantity),
      unit_price: toNumber(row.unit_price),
    }));

    if (!values.invoice_number.trim()) {
      throw new Error('Invoice number is required.');
    }
    if (!values.document_type.trim()) {
      throw new Error('Document Type is required (e.g. INVOICE or ESTIMATION).');
    }
    if (!values.receiver_name.trim()) {
      throw new Error('Customer name (To) is required.');
    }
    if (cleanedItems.length === 0) {
      throw new Error('Please add at least one product item.');
    }
    for (let i = 0; i < cleanedItems.length; i += 1) {
      const it = cleanedItems[i];
      if (!it.item_name) throw new Error(`Row ${i + 1}: Item name is required.`);
      if (it.quantity <= 0) throw new Error(`Row ${i + 1}: Quantity must be greater than 0.`);
      if (it.unit_price < 0) throw new Error(`Row ${i + 1}: Price cannot be negative.`);
    }
    const freight = toNumber(values.freight);
    if (freight < 0) throw new Error('Charge amount cannot be negative.');

    return {
      invoice_number: values.invoice_number.trim(),
      document_type: values.document_type.trim(),
      invoice_date: values.invoice_date,
      receiver_name: values.receiver_name.trim(),
      sender_name: values.sender_name.trim() || 'Raju Fancy Stores',
      freight_label: values.freight_label.trim() || 'Freight',
      freight,
      items: cleanedItems,
    };
  };

  const saveCurrentInvoice = async (values: InvoiceFormValues) => {
    setError(null);
    setNotice(null);
    const payload = buildPayload(values);
    setSaving(true);
    try {
      let saved;
      if (savedInvoiceId) {
        saved = await invoicesApi.update(savedInvoiceId, payload);
        setValue('invoice_number', saved.invoice_number);
        setNotice(
          `${saved.document_type} ${saved.invoice_number} updated in PostgreSQL${
            saved.drive_file_id ? ' & synced to Google Drive' : ''
          }.`
        );
      } else {
        saved = await invoicesApi.create(payload);
        setSavedInvoiceId(saved.id);
        setValue('invoice_number', saved.invoice_number);
        setNotice(
          `${saved.document_type} ${saved.invoice_number} saved to PostgreSQL${
            saved.drive_file_id ? ' & synced to Google Drive' : ''
          }!`
        );
        navigate(`/invoices/${saved.id}/edit`, { replace: true });
      }
      return saved;
    } finally {
      setSaving(false);
    }
  };

  const onSubmit = async (values: InvoiceFormValues) => {
    try {
      await saveCurrentInvoice(values);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Could not save invoice');
    }
  };

  const ensureSavedThenExport = async (mode: 'pdf' | 'jpg' | 'excel' | 'drive') => {
    setError(null);
    setNotice(null);
    setExporting(mode);
    try {
      const values = getValues();
      const saved = await saveCurrentInvoice(values);
      if (!saved) return;

      if (mode === 'pdf') {
        const blob = await invoicesApi.downloadPdf(saved.id);
        triggerBlobDownload(blob, `${saved.invoice_number}.pdf`);
      } else if (mode === 'jpg') {
        const blob = await invoicesApi.downloadJpg(saved.id);
        triggerBlobDownload(blob, `${saved.invoice_number}.jpg`);
      } else if (mode === 'excel') {
        const blob = await invoicesApi.downloadExcel(saved.id);
        triggerBlobDownload(blob, `${saved.invoice_number}.xlsx`);
      } else if (mode === 'drive') {
        await driveApi.syncInvoice(saved.id);
        setNotice(`${saved.invoice_number}.pdf and .jpg uploaded to your Google Drive!`);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Export failed');
    } finally {
      setExporting(null);
    }
  };

  const handleReset = async () => {
    setError(null);
    setNotice(null);
    if (isEditing) {
      await loadInitialData();
      return;
    }
    const nextNum = await invoicesApi.nextNumber(todayIsoDate());
    setSavedInvoiceId(null);
    reset({
      invoice_number: nextNum,
      document_type: 'ESTIMATION',
      invoice_date: todayIsoDate(),
      receiver_name: '',
      sender_name: 'Raju Fancy Stores',
      freight_label: 'Freight',
      freight: '0',
      items: [{ ...EMPTY_ROW }],
    });
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-[#6B5F49]">
        Loading invoice editor...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <span className="inline-block rounded-full border border-[#C99E38]/50 bg-[#F9F1DF] px-3 py-0.5 text-xs font-bold text-[#8E6D20]">
            {watched.invoice_number || 'New Bill'} • {watched.document_type || 'ESTIMATION'}
          </span>
          <h1 className="mt-1 font-serifDisplay text-2xl font-bold text-[#1D1D1D]">
            {savedInvoiceId ? 'Edit Estimation / Bill' : 'New Estimation / Bill'}
          </h1>
        </div>

        <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
          <button
            type="button"
            onClick={() => setPreviewModalOpen(true)}
            className="rfs-btn-outline"
          >
            <Eye className="h-4 w-4" />
            Preview
          </button>
          <button
            type="button"
            onClick={handleReset}
            disabled={saving || Boolean(exporting)}
            className="rfs-btn-outline"
          >
            <RotateCcw className="h-4 w-4" />
            Reset
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Invoice Form */}
      <form onSubmit={handleSubmit(onSubmit)} className="rfs-card space-y-6 p-5 sm:p-6">
        {/* Top Metadata Fields */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Invoice Number *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. RFS_INV_2026_0001"
              className="rfs-input font-semibold"
              {...register('invoice_number', { required: true })}
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Type *
            </label>
            <input
              type="text"
              required
              placeholder="INVOICE / ESTIMATION"
              className="rfs-input font-semibold"
              {...register('document_type', { required: true })}
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Date *
            </label>
            <input
              type="date"
              required
              className="rfs-input"
              {...register('invoice_date', { required: true })}
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              To (Customer Name) *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Godugula Ganesh PKd"
              className="rfs-input"
              {...register('receiver_name', { required: true })}
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              From (Sender Name) *
            </label>
            <input
              type="text"
              required
              className="rfs-input"
              {...register('sender_name', { required: true })}
            />
          </div>
        </div>

        {/* Dynamic Product Items Table */}
        <div>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              Product Items ({fields.length})
            </h2>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={1}
                max={200}
                value={rowsToAdd}
                onChange={(e) => setRowsToAdd(e.target.value)}
                aria-label="Number of rows to add"
                className="rfs-input !w-20 !py-1.5 text-center text-sm font-semibold"
              />
              <button
                type="button"
                onClick={handleBulkAddRows}
                className="rfs-btn-dark !py-2 !text-xs"
              >
                <Plus className="h-4 w-4" />
                Add {Math.max(1, Math.min(200, Math.floor(Number(rowsToAdd) || 1)))}{' '}
                {Math.floor(Number(rowsToAdd) || 1) === 1 ? 'Item' : 'Items'}
              </button>
            </div>
          </div>

          {/* Mobile & Tablet Stacked Item Cards */}
          <div className="space-y-3 md:hidden">
            {fields.map((field, index) => {
              const row = watched.items?.[index];
              const rowAmt = roundMoney(toNumber(row?.quantity) * toNumber(row?.unit_price));
              return (
                <div
                  key={field.id}
                  className="rounded-xl border border-[#DFD2B8] bg-white p-3.5 shadow-sm"
                >
                  <div className="mb-2.5 flex items-center justify-between">
                    <span className="rounded-full bg-[#1D1D1D] px-2.5 py-0.5 text-xs font-bold text-white">
                      Item #{index + 1}
                    </span>
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-bold text-[#9D7824]">{formatINR(rowAmt)}</span>
                      <button
                        type="button"
                        disabled={fields.length <= 1}
                        onClick={() => remove(index)}
                        className="rounded-lg border border-red-200 p-1.5 text-red-600 disabled:opacity-30"
                        title="Remove item"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  <div className="relative mb-2.5">
                    <div className="flex gap-1.5">
                      <input
                        type="text"
                        required
                        placeholder="Item name or pick from catalogue"
                        className="rfs-input"
                        {...register(`items.${index}.item_name`, {
                          required: true,
                          onChange: () => {
                            setValue(`items.${index}.product_id`, null);
                          },
                        })}
                      />
                      <button
                        type="button"
                        onClick={() => {
                          setActiveRowPicker(activeRowPicker === index ? null : index);
                          setPickerQuery('');
                        }}
                        title="Search saved products"
                        className="shrink-0 rounded-xl border border-[#D4C3A1] bg-[#FDF9F0] px-3 text-[#5C503C]"
                      >
                        <Search className="h-4 w-4" />
                      </button>
                    </div>

                    {activeRowPicker === index && (
                      <div className="mt-1.5 rounded-xl border border-[#C99E38] bg-[#FDF9F0] p-2 shadow-lg">
                        <div className="mb-2 flex items-center gap-2">
                          <input
                            type="text"
                            autoFocus
                            placeholder="Search saved products..."
                            value={pickerQuery}
                            onChange={(e) => setPickerQuery(e.target.value)}
                            className="rfs-input !py-1.5 text-xs"
                          />
                          <button
                            type="button"
                            onClick={() => setActiveRowPicker(null)}
                            className="rounded-lg p-1 text-[#6B5F49]"
                          >
                            <X className="h-4 w-4" />
                          </button>
                        </div>
                        <div className="max-h-40 divide-y divide-[#ECE0C8] overflow-y-auto">
                          {filteredPickerProducts.length === 0 ? (
                            <div className="px-2 py-2 text-xs text-[#6B5F49]">
                              No matching products. Close to enter a custom item.
                            </div>
                          ) : (
                            filteredPickerProducts.map((prod) => (
                              <button
                                key={prod.id}
                                type="button"
                                onClick={() => selectCatalogProduct(index, prod)}
                                className="flex w-full items-center justify-between px-2.5 py-2 text-left text-xs hover:bg-[#F9F1DF]"
                              >
                                <span className="font-semibold text-[#1D1D1D]">{prod.name}</span>
                                <span className="font-bold text-[#9D7824]">
                                  {formatINR(prod.default_price)}
                                </span>
                              </button>
                            ))
                          )}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-2.5">
                    <div>
                      <label className="mb-1 block text-[11px] font-semibold uppercase text-[#6B5F49]">
                        Quantity
                      </label>
                      <input
                        type="number"
                        step="any"
                        min="0.001"
                        required
                        className="rfs-input text-center font-semibold"
                        {...register(`items.${index}.quantity`, { required: true })}
                      />
                    </div>
                    <div>
                      <label className="mb-1 block text-[11px] font-semibold uppercase text-[#6B5F49]">
                        Price (₹)
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        min="0"
                        required
                        className="rfs-input text-center font-semibold"
                        {...register(`items.${index}.unit_price`, { required: true })}
                      />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Desktop & Laptop Table */}
          <div className="hidden overflow-x-auto rounded-xl border border-[#DFD2B8] md:block">
            <table className="w-full min-w-[680px] border-collapse text-sm">
              <thead className="bg-[#1D1D1D] text-xs uppercase text-white">
                <tr>
                  <th className="w-14 px-3 py-3 text-center">S.NO</th>
                  <th className="px-3 py-3 text-left">Item Name (Search Catalogue or Type Custom)</th>
                  <th className="w-28 px-3 py-3 text-center">Qnty</th>
                  <th className="w-32 px-3 py-3 text-center">Price (₹)</th>
                  <th className="w-36 px-3 py-3 text-center">Amount</th>
                  <th className="w-16 px-3 py-3 text-center">Remove</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECE0C8] bg-white">
                {fields.map((field, index) => {
                  const row = watched.items?.[index];
                  const rowAmt = roundMoney(toNumber(row?.quantity) * toNumber(row?.unit_price));
                  return (
                    <tr key={field.id} className="align-top">
                      <td className="px-3 py-3 text-center font-bold text-[#5C503C]">
                        {index + 1}
                      </td>
                      <td className="relative px-3 py-2">
                        <div className="flex gap-1.5">
                          <input
                            type="text"
                            required
                            placeholder="Enter item name or pick from catalogue"
                            className="rfs-input !py-2"
                            {...register(`items.${index}.item_name`, {
                              required: true,
                              onChange: () => {
                                setValue(`items.${index}.product_id`, null);
                              },
                            })}
                          />
                          <button
                            type="button"
                            onClick={() => {
                              setActiveRowPicker(activeRowPicker === index ? null : index);
                              setPickerQuery('');
                            }}
                            title="Search saved products"
                            className="shrink-0 rounded-xl border border-[#D4C3A1] bg-[#FDF9F0] px-2.5 text-[#5C503C] hover:border-[#C99E38] hover:text-[#1D1D1D]"
                          >
                            <Search className="h-4 w-4" />
                          </button>
                        </div>

                        {activeRowPicker === index && (
                          <div className="absolute left-3 right-3 top-12 z-30 rounded-xl border border-[#C99E38] bg-[#FDF9F0] p-2 shadow-xl">
                            <div className="mb-2 flex items-center gap-2">
                              <input
                                type="text"
                                autoFocus
                                placeholder="Search saved products..."
                                value={pickerQuery}
                                onChange={(e) => setPickerQuery(e.target.value)}
                                className="rfs-input !py-1.5 text-xs"
                              />
                              <button
                                type="button"
                                onClick={() => setActiveRowPicker(null)}
                                className="rounded-lg p-1 text-[#6B5F49] hover:bg-[#EFE6D2]"
                              >
                                <X className="h-4 w-4" />
                              </button>
                            </div>
                            <div className="max-h-44 divide-y divide-[#ECE0C8] overflow-y-auto">
                              {filteredPickerProducts.length === 0 ? (
                                <div className="px-3 py-2 text-xs text-[#6B5F49]">
                                  No matching saved products. Close to enter as a custom item.
                                </div>
                              ) : (
                                filteredPickerProducts.map((prod) => (
                                  <button
                                    key={prod.id}
                                    type="button"
                                    onClick={() => selectCatalogProduct(index, prod)}
                                    className="flex w-full items-center justify-between px-3 py-2 text-left text-xs hover:bg-[#F9F1DF]"
                                  >
                                    <span className="font-semibold text-[#1D1D1D]">
                                      {prod.name}
                                    </span>
                                    <span className="font-bold text-[#9D7824]">
                                      {formatINR(prod.default_price)}
                                    </span>
                                  </button>
                                ))
                              )}
                            </div>
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2">
                        <input
                          type="number"
                          step="any"
                          min="0.001"
                          required
                          className="rfs-input !py-2 text-center font-semibold"
                          {...register(`items.${index}.quantity`, { required: true })}
                        />
                      </td>
                      <td className="px-3 py-2">
                        <input
                          type="number"
                          step="0.01"
                          min="0"
                          required
                          className="rfs-input !py-2 text-center font-semibold"
                          {...register(`items.${index}.unit_price`, { required: true })}
                        />
                      </td>
                      <td className="px-3 py-3 text-center font-bold text-[#1D1D1D]">
                        {formatINR(rowAmt)}
                      </td>
                      <td className="px-3 py-2 text-center">
                        <button
                          type="button"
                          disabled={fields.length <= 1}
                          onClick={() => remove(index)}
                          className="rounded-lg p-2 text-red-600 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-30"
                          title="Remove item"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => append({ ...EMPTY_ROW })}
              className="rfs-btn-outline !py-2 !text-xs"
            >
              <Plus className="h-4 w-4" />
              Add 1 Row
            </button>
          </div>
        </div>

        {/* Custom Charge Label + Amount & Totals Strip */}
        <div className="grid grid-cols-1 items-end gap-4 border-t border-[#ECE0C8] pt-5 md:grid-cols-12">
          <div className="md:col-span-3">
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Extra Charge Label *
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Freight, Packing, Transport"
              className="rfs-input font-semibold"
              {...register('freight_label', { required: true })}
            />
          </div>

          <div className="md:col-span-3">
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Charge Amount (₹)
            </label>
            <input
              type="number"
              step="0.01"
              min="0"
              className="rfs-input font-semibold"
              {...register('freight')}
            />
          </div>

          <div className="flex flex-wrap items-center justify-end gap-4 md:col-span-6">
            <div className="rounded-xl border border-[#DFD2B8] bg-[#F9F1DF] px-4 py-2.5 text-center">
              <div className="text-[11px] font-semibold uppercase text-[#6B5F49]">Subtotal</div>
              <div className="text-lg font-bold text-[#1D1D1D]">{formatINR(subtotal)}</div>
            </div>
            <div className="rounded-xl border border-[#DFD2B8] bg-[#F8EBD2] px-4 py-2.5 text-center">
              <div className="text-[11px] font-semibold uppercase text-[#6B5F49]">
                {(watched.freight_label || 'Freight').replace(/:+$/, '')}
              </div>
              <div className="text-lg font-bold text-[#1D1D1D]">{formatINR(freightVal)}</div>
            </div>
            <div className="rounded-xl border border-[#C99E38] bg-[#1D1D1D] px-5 py-2.5 text-center text-white">
              <div className="text-[11px] font-semibold uppercase text-[#E3C778]">Grand Total</div>
              <div className="text-xl font-bold">{formatINR(grandTotal, true)}</div>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="grid grid-cols-1 gap-2.5 border-t border-[#ECE0C8] pt-5 sm:flex sm:flex-wrap sm:items-center sm:justify-end sm:gap-3">
          <button
            type="submit"
            disabled={saving || Boolean(exporting)}
            className="rfs-btn-gold w-full px-6 sm:w-auto"
          >
            <Save className="h-4 w-4" />
            {saving ? 'Saving...' : savedInvoiceId ? 'Update Bill' : 'Save Bill'}
          </button>

          <button
            type="button"
            disabled={saving || Boolean(exporting)}
            onClick={() => ensureSavedThenExport('pdf')}
            className="rfs-btn-dark w-full sm:w-auto"
          >
            <FileText className="h-4 w-4" />
            {exporting === 'pdf' ? 'Generating PDF...' : 'Download PDF'}
          </button>

          <button
            type="button"
            disabled={saving || Boolean(exporting)}
            onClick={() => ensureSavedThenExport('jpg')}
            className="rfs-btn-outline w-full sm:w-auto"
          >
            <ImageIcon className="h-4 w-4" />
            {exporting === 'jpg' ? 'Generating JPG...' : 'Save as JPG'}
          </button>

          <button
            type="button"
            disabled={saving || Boolean(exporting)}
            onClick={() => ensureSavedThenExport('excel')}
            className="rfs-btn-outline w-full sm:w-auto"
          >
            <FileSpreadsheet className="h-4 w-4" />
            {exporting === 'excel' ? 'Generating Excel...' : 'Export Excel'}
          </button>

          {user?.google_drive_connected && (
            <button
              type="button"
              disabled={saving || Boolean(exporting)}
              onClick={() => ensureSavedThenExport('drive')}
              className="rfs-btn-outline w-full !border-emerald-300 !bg-emerald-50 !text-emerald-800 hover:!bg-emerald-100 sm:w-auto"
            >
              <Cloud className="h-4 w-4" />
              {exporting === 'drive' ? 'Uploading...' : 'Save to Google Drive'}
            </button>
          )}
        </div>
      </form>

      {/* Embedded Live Invoice Preview */}
      <div className="rfs-card space-y-3 p-4 sm:p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-serifDisplay text-lg font-bold text-[#1D1D1D]">
              Live Approved Invoice Preview (A4 Landscape)
            </h2>
            <p className="text-xs text-[#6B5F49]">
              Updates immediately as you type. Exported PDF matches this exact template.
            </p>
          </div>
        </div>
        <InvoicePreview
          documentType={watched.document_type}
          invoiceDate={watched.invoice_date}
          receiverName={watched.receiver_name}
          senderName={watched.sender_name}
          freightLabel={watched.freight_label}
          freight={watched.freight}
          items={watched.items || []}
        />
      </div>

      {/* Fullscreen Preview Modal */}
      {previewModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="max-h-[95vh] w-full max-w-6xl overflow-y-auto rounded-2xl border border-[#C99E38] bg-[#F6F1E6] p-4 sm:p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-serifDisplay text-xl font-bold text-[#1D1D1D]">
                {watched.document_type || 'INVOICE'} Preview — {watched.invoice_number}
              </h3>
              <button
                type="button"
                onClick={() => setPreviewModalOpen(false)}
                className="rounded-xl border border-[#D4C3A1] bg-white p-2 text-[#1D1D1D] hover:border-[#C99E38]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <InvoicePreview
              documentType={watched.document_type}
              invoiceDate={watched.invoice_date}
              receiverName={watched.receiver_name}
              senderName={watched.sender_name}
              freightLabel={watched.freight_label}
              freight={watched.freight}
              items={watched.items || []}
            />
          </div>
        </div>
      )}
    </div>
  );
}
