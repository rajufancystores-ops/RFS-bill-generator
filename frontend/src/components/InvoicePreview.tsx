import { Calendar, Phone } from 'lucide-react';
import rfsLogo from '../assets/rfs-logo.png';
import rfsWatermark from '../assets/rfs-watermark.png';
import { formatINR, formatInvoiceDate, formatQty, roundMoney, toNumber } from '../utils/format';

export interface PreviewItem {
  item_name: string;
  quantity: number | string;
  unit_price: number | string;
}

interface InvoicePreviewProps {
  documentType?: string;
  invoiceDate: string;
  receiverName: string;
  senderName: string;
  freightLabel?: string;
  freight: number | string;
  items: PreviewItem[];
}

export function InvoicePreview({
  documentType = 'INVOICE',
  invoiceDate,
  receiverName,
  senderName,
  freightLabel = 'Freight',
  freight,
  items,
}: InvoicePreviewProps) {
  const displayType = (documentType || 'INVOICE').trim() || 'INVOICE';
  const displayFreightLabel = `${(freightLabel || 'Freight').trim().replace(/:+$/, '') || 'Freight'}:`;
  const normalizedItems = items.map((it, idx) => {
    const qty = toNumber(it.quantity);
    const price = toNumber(it.unit_price);
    const amount = roundMoney(qty * price);
    return {
      serial: idx + 1,
      name: it.item_name || '—',
      qty,
      price,
      amount,
    };
  });

  const subtotal = normalizedItems.reduce((acc, row) => roundMoney(acc + row.amount), 0);
  const freightVal = roundMoney(toNumber(freight));
  const grandTotal = roundMoney(subtotal + freightVal);

  // Pad short previews up to 7 visual row slots so watermark and proportions match the approved template
  const emptyPadCount = normalizedItems.length < 7 ? 7 - normalizedItems.length : 0;

  return (
    <div className="w-full overflow-x-auto">
      <div
        className="relative mx-auto min-w-[740px] max-w-[960px] overflow-hidden bg-[#FDF9F0] p-3.5 text-[#171717] shadow-md select-none"
        style={{ aspectRatio: '297 / 210' }}
      >
        {/* Top-Right diagonal black & gold ribbon */}
        <div
          className="pointer-events-none absolute right-0 top-0 z-10 h-20 w-20 overflow-hidden"
          aria-hidden="true"
        >
          <div className="absolute -right-8 top-2 h-5 w-28 rotate-45 bg-[#1D1D1D]" />
          <div className="absolute -right-9 top-6 h-2.5 w-32 rotate-45 bg-[#C99E38]" />
        </div>

        {/* Bottom-Left diagonal black & gold ribbon */}
        <div
          className="pointer-events-none absolute bottom-0 left-0 z-10 h-20 w-20 overflow-hidden"
          aria-hidden="true"
        >
          <div className="absolute -left-8 bottom-2 h-5 w-28 rotate-45 bg-[#1D1D1D]" />
          <div className="absolute -left-9 bottom-6 h-2.5 w-32 rotate-45 bg-[#C99E38]" />
        </div>

        {/* Outer charcoal & inner gold frame */}
        <div className="relative flex h-full flex-col justify-between border border-[#1D1D1D] p-[3px]">
          <div className="flex h-full flex-col justify-between border-[1.5px] border-[#C99E38] px-5 pb-3 pt-3">
            {/* HEADER */}
            <div className="flex items-center">
              <div className="flex w-[22%] items-center justify-center border-r border-[#1D1D1D] pr-3">
                <img
                  src={rfsLogo}
                  alt="RFS Crown Logo"
                  className="h-16 w-auto object-contain"
                />
              </div>

              {/* Center Shop Branding — clean open right side, NO right vertical divider */}
              <div className="flex w-[78%] flex-col items-center justify-center pr-[10%] text-center">
                <h1 className="font-serifDisplay text-[32px] font-bold leading-none tracking-tight text-[#171717]">
                  Raju Fancy Stores
                </h1>
                <div className="mt-1.5 flex items-center gap-2.5">
                  <span className="h-[2px] w-10 bg-gradient-to-r from-transparent to-[#C99E38]" />
                  <span className="font-sansBody text-[10px] font-semibold tracking-[0.2em] text-[#222222]">
                    RETAIL &amp; WHOLESALE GOODS
                  </span>
                  <span className="h-[2px] w-10 bg-gradient-to-l from-transparent to-[#C99E38]" />
                </div>
                <div className="mt-1.5 flex items-center justify-center gap-2 text-[13px] font-bold text-[#171717]">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[#C99E38] text-white">
                    <Phone className="h-3 w-3 fill-white" />
                  </span>
                  <span>9490049030</span>
                  <span className="text-[#888]">|</span>
                  <span>8885022707</span>
                </div>
              </div>
            </div>

            {/* DATE | TO | FROM STRIP */}
            <div className="mt-2 grid grid-cols-12 items-center rounded-lg border border-[#9D7824] bg-[#F9F1DF] py-1.5 text-[12px]">
              <div className="col-span-4 flex items-center justify-center gap-1.5 border-r border-[#1D1D1D] px-2 text-center">
                <Calendar className="h-3.5 w-3.5 shrink-0 text-[#1D1D1D]" />
                <span className="font-serifBody font-bold">Date:</span>
                <span className="font-sansBody font-semibold">
                  {formatInvoiceDate(invoiceDate) || '—'}
                </span>
              </div>
              <div className="col-span-4 flex items-center justify-center gap-1 border-r border-[#1D1D1D] px-2 text-center">
                <span className="font-serifBody font-bold">To:</span>
                <span className="truncate font-sansBody font-semibold">
                  {receiverName || 'Customer Name'}
                </span>
              </div>
              <div className="col-span-4 flex items-center justify-center gap-1 px-2 text-center">
                <span className="font-serifBody font-bold">From:</span>
                <span className="truncate font-sansBody font-semibold">
                  {senderName || 'Raju Fancy Stores'}
                </span>
              </div>
            </div>

            {/* INVOICE TITLE PLAQUE */}
            <div className="my-2 flex items-center justify-center gap-3">
              <div className="flex flex-col items-end gap-1">
                <span className="h-[2.5px] w-16 bg-gradient-to-r from-transparent to-[#C99E38]" />
                <span className="h-[1px] w-12 bg-gradient-to-r from-transparent to-[#C99E38]" />
              </div>
              <div className="rounded-xl border-[1.5px] border-[#C99E38] bg-[#1D1D1D] px-10 py-1 text-center shadow-sm">
                <span className="font-serifDisplay text-[18px] font-bold tracking-[0.12em] text-white">
                  {displayType}
                </span>
              </div>
              <div className="flex flex-col items-start gap-1">
                <span className="h-[2.5px] w-16 bg-gradient-to-l from-transparent to-[#C99E38]" />
                <span className="h-[1px] w-12 bg-gradient-to-l from-transparent to-[#C99E38]" />
              </div>
            </div>

            {/* PRODUCT TABLE + WATERMARK + FREIGHT/TOTAL */}
            <div className="relative flex-1 overflow-hidden rounded-t-md border border-[#C4B18D] bg-[#FDF9F0]">
              {/* Center RFS Watermark behind table text */}
              <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
                <img
                  src={rfsWatermark}
                  alt=""
                  aria-hidden="true"
                  className="h-36 w-auto object-contain opacity-85"
                />
              </div>

              <table className="relative z-10 w-full border-collapse text-center text-[12px]">
                <thead>
                  <tr className="bg-[#1D1D1D] text-white">
                    <th className="w-[11%] border-r border-[#4B4B4B] py-1.5 font-semibold">S.NO</th>
                    <th className="w-[41%] border-r border-[#4B4B4B] py-1.5 font-semibold">Items</th>
                    <th className="w-[15%] border-r border-[#4B4B4B] py-1.5 font-semibold">Qnty</th>
                    <th className="w-[15%] border-r border-[#4B4B4B] py-1.5 font-semibold">Price</th>
                    <th className="w-[18%] py-1.5 font-semibold">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {normalizedItems.map((row) => (
                    <tr key={row.serial} className="border-t border-[#C4B18D]/85">
                      <td className="border-r border-[#C4B18D]/85 py-1 font-bold">{row.serial}</td>
                      <td className="border-r border-[#C4B18D]/85 px-2 py-1 text-center font-semibold">
                        {row.name}
                      </td>
                      <td className="border-r border-[#C4B18D]/85 py-1 font-bold">
                        {formatQty(row.qty)}
                      </td>
                      <td className="border-r border-[#C4B18D]/85 py-1 font-bold">
                        {formatINR(row.price)}
                      </td>
                      <td className="py-1 font-bold">{formatINR(row.amount)}</td>
                    </tr>
                  ))}

                  {Array.from({ length: emptyPadCount }).map((_, idx) => (
                    <tr key={`pad-${idx}`} className="border-t border-[#C4B18D]/70">
                      <td className="border-r border-[#C4B18D]/70 py-2.5">&nbsp;</td>
                      <td className="border-r border-[#C4B18D]/70 py-2.5">&nbsp;</td>
                      <td className="border-r border-[#C4B18D]/70 py-2.5">&nbsp;</td>
                      <td className="border-r border-[#C4B18D]/70 py-2.5">&nbsp;</td>
                      <td className="py-2.5">&nbsp;</td>
                    </tr>
                  ))}

                  {/* FREIGHT / CUSTOM CHARGE ROW - strictly under Price & Amount columns */}
                  <tr className="border-t border-[#C4B18D]">
                    <td colSpan={3} className="border-r border-[#C4B18D]" />
                    <td className="border-r border-[#C4B18D] bg-[#F8EBD2] px-1 py-1.5 font-bold text-[#171717]">
                      {displayFreightLabel}
                    </td>
                    <td className="bg-[#F8EBD2] py-1.5 font-bold text-[#171717]">
                      {formatINR(freightVal)}
                    </td>
                  </tr>

                  {/* TOTAL ROW - Charcoal + Gold border strictly under Price & Amount columns */}
                  <tr className="border-t border-[#C4B18D]">
                    <td colSpan={3} />
                    <td className="border border-[#C99E38] bg-[#1D1D1D] py-1.5 text-[13px] font-bold text-white">
                      Total:
                    </td>
                    <td className="border border-[#C99E38] bg-[#1D1D1D] py-1.5 text-[13.5px] font-bold text-white">
                      {formatINR(grandTotal, true)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* FOOTER ORNAMENT */}
            <div className="mt-2 flex items-center justify-center gap-2">
              <span className="h-[2px] w-28 bg-gradient-to-r from-transparent to-[#C99E38]" />
              <div className="flex items-center gap-1 text-[#C99E38]">
                <span className="inline-block h-2.5 w-4 rounded-full border-[1.5px] border-[#C99E38]" />
                <span className="inline-block h-3 w-3 rotate-45 border-[1.5px] border-[#C99E38] bg-[#FDF9F0]" />
                <span className="inline-block h-2.5 w-4 rounded-full border-[1.5px] border-[#C99E38]" />
              </div>
              <span className="h-[2px] w-28 bg-gradient-to-l from-transparent to-[#C99E38]" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
