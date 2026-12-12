import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import rfsLogo from './assets/rfs-logo.png';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { AppLayout } from './layouts/AppLayout';
import { DashboardPage } from './pages/DashboardPage';
import { DriveStoragePage } from './pages/DriveStoragePage';
import { InvoiceEditorPage } from './pages/InvoiceEditorPage';
import { InvoiceHistoryPage } from './pages/InvoiceHistoryPage';
import { ProductsPage } from './pages/ProductsPage';

function SingleAdminGate({ children }: { children: React.ReactNode }) {
  const { user, loading, error, refreshUser } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#F6F1E6] p-4 text-center">
        <img src={rfsLogo} alt="RFS Logo" className="mb-4 h-16 w-auto object-contain" />
        <div className="font-serifDisplay text-xl font-bold text-[#1D1D1D]">
          Raju Fancy Stores (RFS)
        </div>
        <p className="mt-1 text-sm text-[#6B5F49]">Opening RFS Billing Suite...</p>
      </div>
    );
  }
  if (!user) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#F6F1E6] p-4 text-center">
        <div className="rfs-card max-w-md p-6">
          <img src={rfsLogo} alt="RFS Logo" className="mx-auto mb-3 h-14 w-auto object-contain" />
          <h1 className="font-serifDisplay text-xl font-bold text-[#1D1D1D]">
            Connecting to RFS Server
          </h1>
          <p className="mt-2 text-sm text-[#6B5F49]">
            {error || 'The backend service is waking up or unreachable.'}
          </p>
          <button type="button" onClick={refreshUser} className="rfs-btn-gold mt-5 w-full">
            Retry Connection
          </button>
        </div>
      </div>
    );
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/"
            element={
              <SingleAdminGate>
                <AppLayout />
              </SingleAdminGate>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="invoices/new" element={<InvoiceEditorPage />} />
            <Route path="invoices/:id/edit" element={<InvoiceEditorPage />} />
            <Route path="invoices" element={<InvoiceHistoryPage />} />
            <Route path="products" element={<ProductsPage />} />
            <Route path="drive" element={<DriveStoragePage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
