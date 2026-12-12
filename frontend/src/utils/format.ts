const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export function toNumber(val: number | string | null | undefined): number {
  const n = Number(val ?? 0);
  return Number.isFinite(n) ? n : 0;
}

export function roundMoney(val: number): number {
  return Math.round((val + Number.EPSILON) * 100) / 100;
}

export function formatINR(val: number | string | null | undefined, withSuffix = false): string {
  const num = roundMoney(toNumber(val));
  const abs = Math.abs(num);
  const fixed = abs.toFixed(2);
  const [intPart, decPart] = fixed.split('.');
  const formattedInt = Number(intPart).toLocaleString('en-IN');
  const sign = num < 0 ? '-' : '';
  const body = decPart === '00' ? `${sign}₹${formattedInt}` : `${sign}₹${formattedInt}.${decPart}`;
  return withSuffix ? `${body}/-` : body;
}

export function formatQty(val: number | string | null | undefined): string {
  const num = toNumber(val);
  if (Number.isInteger(num)) return String(num);
  return String(Number(num.toFixed(3)));
}

export function formatInvoiceDate(isoDate: string): string {
  if (!isoDate) return '';
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  const [y, m, d] = parts;
  const mIdx = Number(m) - 1;
  const mon = MONTHS[mIdx] ?? m;
  return `${d.padStart(2, '0')}-${mon}-${y}`;
}

export function todayIsoDate(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
