import React, { useState } from 'react';
import { CheckCircle2, KeyRound, X } from 'lucide-react';
import { authApi } from '../services/api';

interface ChangePinModalProps {
  open: boolean;
  onClose: () => void;
}

export function ChangePinModal({ open, onClose }: ChangePinModalProps) {
  const [currentPin, setCurrentPin] = useState('');
  const [newPin, setNewPin] = useState('');
  const [confirmPin, setConfirmPin] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  if (!open) return null;

  const resetAndClose = () => {
    setCurrentPin('');
    setNewPin('');
    setConfirmPin('');
    setError(null);
    setSuccess(null);
    onClose();
  };

  const handleDigits = (val: string) => val.replace(/\D/g, '').slice(0, 4);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!currentPin.trim()) {
      setError('Please enter your current PIN.');
      return;
    }
    if (!/^\d{4}$/.test(newPin)) {
      setError('New PIN must be exactly 4 digits.');
      return;
    }
    if (newPin !== confirmPin) {
      setError('New PIN and Confirm PIN do not match.');
      return;
    }

    setSaving(true);
    try {
      const res = await authApi.changePin(currentPin, newPin, confirmPin);
      setSuccess(res.message || 'PIN updated successfully.');
      setCurrentPin('');
      setNewPin('');
      setConfirmPin('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Could not update PIN.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-sm rounded-2xl border border-[#DFD2B8] bg-[#FDF9F0] p-6 shadow-xl">
        <div className="flex items-center justify-between border-b border-[#ECE0C8] pb-3">
          <h3 className="flex items-center gap-2 font-serifDisplay text-lg font-bold text-[#1D1D1D]">
            <KeyRound className="h-5 w-5 text-[#C99E38]" />
            Change Admin PIN
          </h3>
          <button
            type="button"
            onClick={resetAndClose}
            className="rounded-lg p-1 text-[#6C614D] hover:bg-[#EFE6D2]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700">
              {error}
            </div>
          )}
          {success && (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{success}</span>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Current PIN *
            </label>
            <input
              type="password"
              inputMode="numeric"
              required
              maxLength={6}
              placeholder="Enter current PIN"
              value={currentPin}
              onChange={(e) => setCurrentPin(e.target.value.replace(/\D/g, '').slice(0, 6))}
              className="rfs-input text-center text-lg font-bold tracking-[0.4em]"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              New 4-Digit PIN *
            </label>
            <input
              type="password"
              inputMode="numeric"
              required
              maxLength={4}
              placeholder="••••"
              value={newPin}
              onChange={(e) => setNewPin(handleDigits(e.target.value))}
              className="rfs-input text-center text-lg font-bold tracking-[0.4em]"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Confirm New PIN *
            </label>
            <input
              type="password"
              inputMode="numeric"
              required
              maxLength={4}
              placeholder="••••"
              value={confirmPin}
              onChange={(e) => setConfirmPin(handleDigits(e.target.value))}
              className="rfs-input text-center text-lg font-bold tracking-[0.4em]"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={resetAndClose} className="rfs-btn-outline">
              Close
            </button>
            <button type="submit" disabled={saving} className="rfs-btn-gold">
              {saving ? 'Updating...' : 'Save New PIN'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
