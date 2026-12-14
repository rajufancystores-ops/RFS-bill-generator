import axios from 'axios';
import type {
  DashboardSummary,
  DriveFileEntry,
  DriveStatus,
  Invoice,
  InvoiceListResponse,
  Product,
  User,
} from '../types';

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 45000,
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('rfs_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !String(error.config?.url || '').includes('/api/auth/')) {
      sessionStorage.removeItem('rfs_access_token');
      window.dispatchEvent(new Event('rfs:unauthorized'));
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  pinLogin: async (pin: string) => {
    const { data } = await api.post<{ access_token: string; user: User }>('/api/auth/pin-login', {
      pin,
    });
    return data;
  },
  changePin: async (current_pin: string, new_pin: string, confirm_pin: string) => {
    const { data } = await api.post<{ message: string }>('/api/auth/change-pin', {
      current_pin,
      new_pin,
      confirm_pin,
    });
    return data;
  },
  login: async (username: string, password: string) => {
    const { data } = await api.post<{ access_token: string; user: User }>('/api/auth/login', {
      username,
      password,
    });
    return data;
  },
  me: async () => {
    const { data } = await api.get<User>('/api/auth/me');
    return data;
  },
  logout: async () => {
    await api.post('/api/auth/logout');
  },
};

export const dashboardApi = {
  summary: async () => {
    const { data } = await api.get<DashboardSummary>('/api/dashboard/summary');
    return data;
  },
};

export const productsApi = {
  list: async (search?: string, activeOnly = false) => {
    const { data } = await api.get<{ items: Product[]; total: number }>('/api/products', {
      params: { search: search || undefined, active_only: activeOnly },
    });
    return data;
  },
  create: async (payload: { name: string; default_price: number; is_active: boolean }) => {
    const { data } = await api.post<Product>('/api/products', payload);
    return data;
  },
  update: async (
    id: number,
    payload: { name?: string; default_price?: number; is_active?: boolean }
  ) => {
    const { data } = await api.put<Product>(`/api/products/${id}`, payload);
    return data;
  },
  remove: async (id: number) => {
    await api.delete(`/api/products/${id}`);
  },
};

export interface InvoicePayload {
  invoice_number?: string;
  document_type: string;
  invoice_date: string;
  receiver_name: string;
  sender_name: string;
  freight_label: string;
  freight: number;
  items: {
    product_id: number | null;
    item_name: string;
    quantity: number;
    unit_price: number;
  }[];
}

export const invoicesApi = {
  nextNumber: async (invoiceDate?: string) => {
    const { data } = await api.get<{ invoice_number: string }>('/api/invoices/next-number', {
      params: { invoice_date: invoiceDate || undefined },
    });
    return data.invoice_number;
  },
  list: async (params: {
    search?: string;
    date_from?: string;
    date_to?: string;
    page?: number;
    page_size?: number;
  }) => {
    const { data } = await api.get<InvoiceListResponse>('/api/invoices', { params });
    return data;
  },
  get: async (id: number) => {
    const { data } = await api.get<Invoice>(`/api/invoices/${id}`);
    return data;
  },
  create: async (payload: InvoicePayload) => {
    const { data } = await api.post<Invoice>('/api/invoices', payload);
    return data;
  },
  update: async (id: number, payload: InvoicePayload) => {
    const { data } = await api.put<Invoice>(`/api/invoices/${id}`, payload);
    return data;
  },
  duplicate: async (id: number) => {
    const { data } = await api.post<Invoice>(`/api/invoices/${id}/duplicate`);
    return data;
  },
  remove: async (id: number) => {
    await api.delete(`/api/invoices/${id}`);
  },
  downloadPdf: async (id: number) => {
    const { data } = await api.get<Blob>(`/api/invoices/${id}/pdf`, { responseType: 'blob' });
    return data;
  },
  downloadJpg: async (id: number) => {
    const { data } = await api.get<Blob>(`/api/invoices/${id}/jpg`, { responseType: 'blob' });
    return data;
  },
  downloadExcel: async (id: number) => {
    const { data } = await api.get<Blob>(`/api/invoices/${id}/excel`, { responseType: 'blob' });
    return data;
  },
  downloadBackup: async () => {
    const { data } = await api.get<Blob>('/api/invoices/backup', { responseType: 'blob' });
    return data;
  },
};

export const driveApi = {
  status: async () => {
    const { data } = await api.get<DriveStatus>('/api/drive/status');
    return data;
  },
  getAuthUrl: async () => {
    const { data } = await api.get<{ auth_url: string }>('/api/drive/auth-url');
    return data.auth_url;
  },
  disconnect: async () => {
    await api.post('/api/drive/disconnect');
  },
  syncInvoice: async (invoiceId: number) => {
    const { data } = await api.post(`/api/drive/sync/${invoiceId}`);
    return data;
  },
  listFiles: async () => {
    const { data } = await api.get<{ connected: boolean; files: DriveFileEntry[] }>(
      '/api/drive/files'
    );
    return data;
  },
  downloadFile: async (fileId: string) => {
    const { data } = await api.get<Blob>(`/api/drive/files/${fileId}/download`, {
      responseType: 'blob',
    });
    return data;
  },
};
