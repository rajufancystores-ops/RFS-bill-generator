import React, { useEffect, useRef, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Delete, Lock, ShieldCheck } from 'lucide-react';
import rfsLogo from './assets/rfs-logo.png';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { AppLayout } from './layouts/AppLayout';
import { DashboardPage } from './pages/DashboardPage';
import { DriveStoragePage } from './pages/DriveStoragePage';
import { InvoiceEditorPage } from './pages/InvoiceEditorPage';
import { InvoiceHistoryPage } from './pages/InvoiceHistoryPage';
import { ProductsPage } from './pages/ProductsPage';

function PinLockScreen() {
  const { loginWithPin } = useAuth();
  const [pin, setPin] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const submitPin = async (candidate: string) => {
    if (!candidate.trim() || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await loginWithPin(candidate);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Incorrect PIN code. Please try again.');
      setPin('');
      inputRef.current?.focus();
    } finally {
      setSubmitting(false);
    }
  };

  const handleInputChange = (value: string) => {
    const digitsOnly = value.replace(/\D/g, '').slice(0, 6);
    setPin(digitsOnly);
    setError(null);
    if (digitsOnly.length === 4) {
      submitPin(digitsOnly);
    }
  };

  const handlePadPress = (digit: string) => {
    if (submitting) return;
    const next = (pin + digit).slice(0, 6);
    setPin(next);
    setError(null);
    if (next.length === 4) {
      submitPin(next);
    }
  };

  const handleBackspace = () => {
    if (submitting) return;
    setPin((prev) => prev.slice(0, -1));
    setError(null);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F1E6] p-4">
      <div className="w-full max-w-sm rounded-3xl border border-[#DFD2B8] bg-[#FDF9F0] p-6 shadow-xl sm:p-8">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-[#C99E38]/40 bg-white p-2 shadow-sm">
            <img src={rfsLogo} alt="RFS Logo" className="h-full w-full object-contain" />
          </div>
          <h1 className="mt-3 font-serifDisplay text-2xl font-bold text-[#1D1D1D]">
            Raju Fancy Stores
          </h1>
          <p className="mt-0.5 text-[11px] font-semibold tracking-[0.2em] text-[#8E6D20]">
            RETAIL &amp; WHOLESALE GOODS
          </p>
          <div className="mt-3 inline-flex items-center gap-1.5 rounded-full border border-[#DFD2B8] bg-[#F9F1DF] px-3.5 py-1 text-xs font-semibold text-[#52493A]">
            <Lock className="h-3.5 w-3.5 text-[#9D7824]" />
            Enter Admin PIN to Open
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitPin(pin);
          }}
          className="mt-6 space-y-4"
        >
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-center text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          {/* 4-dot PIN indicator */}
          <div className="flex justify-center gap-3 py-1" aria-hidden="true">
            {[0, 1, 2, 3].map((idx) => (
              <span
                key={idx}
                className={`h-3.5 w-3.5 rounded-full border transition ${
                  pin.length > idx
                    ? 'scale-110 border-[#C99E38] bg-[#1D1D1D]'
                    : 'border-[#C9B691] bg-white'
                }`}
              />
            ))}
          </div>

          <input
            ref={inputRef}
            type="password"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="••••"
            value={pin}
            onChange={(e) => handleInputChange(e.target.value)}
            className="rfs-input py-3 text-center text-xl font-bold tracking-[0.5em]"
            aria-label="Admin PIN"
          />

          {/* Touch-friendly keypad for mobile & tablet */}
          <div className="grid grid-cols-3 gap-2.5 pt-1">
            {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((digit) => (
              <button
                key={digit}
                type="button"
                disabled={submitting}
                onClick={() => handlePadPress(digit)}
                className="flex h-12 items-center justify-center rounded-xl border border-[#DFD2B8] bg-white text-lg font-bold text-[#1D1D1D] shadow-sm transition active:scale-95 hover:border-[#C99E38] hover:bg-[#F9F1DF]"
              >
                {digit}
              </button>
            ))}
            <button
              type="button"
              disabled={submitting}
              onClick={() => {
                setPin('');
                setError(null);
              }}
              className="flex h-12 items-center justify-center rounded-xl border border-[#DFD2B8] bg-[#F9F1DF] text-xs font-bold uppercase text-[#6B5F49] transition active:scale-95 hover:border-[#C99E38]"
            >
              Clear
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => handlePadPress('0')}
              className="flex h-12 items-center justify-center rounded-xl border border-[#DFD2B8] bg-white text-lg font-bold text-[#1D1D1D] shadow-sm transition active:scale-95 hover:border-[#C99E38] hover:bg-[#F9F1DF]"
            >
              0
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={handleBackspace}
              aria-label="Backspace"
              className="flex h-12 items-center justify-center rounded-xl border border-[#DFD2B8] bg-[#F9F1DF] text-[#1D1D1D] transition active:scale-95 hover:border-[#C99E38]"
            >
              <Delete className="h-5 w-5" />
            </button>
          </div>

          <button
            type="submit"
            disabled={submitting || pin.length === 0}
            className="rfs-btn-dark w-full py-3 text-sm"
          >
            <ShieldCheck className="h-4 w-4" />
            {submitting ? 'Verifying PIN...' : 'Unlock RFS Billing'}
          </button>
        </form>
      </div>
    </div>
  );
}

function PinGate({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#F6F1E6] p-4 text-center">
        <img src={rfsLogo} alt="RFS Logo" className="mb-4 h-16 w-auto object-contain" />
        <div className="font-serifDisplay text-xl font-bold text-[#1D1D1D]">
          Raju Fancy Stores (RFS)
        </div>
        <p className="mt-1 text-sm text-[#6B5F49]">Loading RFS Billing Suite...</p>
      </div>
    );
  }
  if (!user) {
    return <PinLockScreen />;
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
              <PinGate>
                <AppLayout />
              </PinGate>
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
