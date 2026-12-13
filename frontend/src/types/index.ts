export interface User {
  id: number;
  username: string;
  google_drive_connected: boolean;
  google_drive_email: string | null;
  created_at: string;
}

export interface Product {
  id: number;
  name: string;
  default_price: string | number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface InvoiceItem {
  id?: number;
  product_id: number | null;
  item_name: string;
  quantity: number | string;
  unit_price: number | string;
  amount?: number | string;
  serial_number?: number;
}

export interface Invoice {
  id: number;
  invoice_number: string;
  document_type: string;
  invoice_date: string;
  receiver_name: string;
  sender_name: string;
  subtotal: string | number;
  freight_label: string;
  freight: string | number;
  grand_total: string | number;
  drive_file_id: string | null;
  drive_web_view_link: string | null;
  drive_synced_at: string | null;
  created_at: string;
  updated_at: string;
  items: InvoiceItem[];
}

export interface InvoiceSummary {
  id: number;
  invoice_number: string;
  document_type: string;
  invoice_date: string;
  receiver_name: string;
  sender_name: string;
  subtotal: string | number;
  freight_label: string;
  freight: string | number;
  grand_total: string | number;
  item_count: number;
  drive_file_id: string | null;
  drive_web_view_link: string | null;
  drive_synced_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvoiceListResponse {
  items: InvoiceSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface DashboardSummary {
  total_invoices: number;
  total_sales: string | number;
  today_invoices: number;
  today_sales: string | number;
  total_products: number;
  recent_invoices: {
    id: number;
    invoice_number: string;
    invoice_date: string;
    receiver_name: string;
    grand_total: string | number;
    item_count: number;
    drive_file_id: string | null;
    created_at: string;
  }[];
  recent_customers: {
    receiver_name: string;
    invoice_count: number;
    total_spent: string | number;
    last_invoice_date: string;
  }[];
}

export interface DriveStatus {
  configured: boolean;
  connected: boolean;
  email: string | null;
  folder_id: string | null;
  folder_name: string;
}

export interface DriveFileEntry {
  id: string;
  name: string;
  mime_type: string | null;
  size: number | null;
  modified_time: string | null;
  web_view_link: string | null;
}
