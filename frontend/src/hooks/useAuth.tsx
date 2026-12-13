import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi } from '../services/api';
import type { User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  error: string | null;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const ensureSession = useCallback(async (showSpinner = true) => {
    if (showSpinner) {
      setLoading(true);
    }
    setError(null);
    const token = localStorage.getItem('rfs_access_token');
    if (token) {
      try {
        const me = await authApi.me();
        setUser(me);
        setLoading(false);
        return;
      } catch {
        localStorage.removeItem('rfs_access_token');
      }
    }

    try {
      const res = await authApi.autoLogin();
      localStorage.setItem('rfs_access_token', res.access_token);
      setUser(res.user);
    } catch (err: any) {
      setUser(null);
      setError(err.response?.data?.detail || 'Unable to connect to RFS backend server.');
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    await ensureSession(false);
  }, [ensureSession]);

  useEffect(() => {
    ensureSession(true);
    const handleUnauthorized = () => {
      localStorage.removeItem('rfs_access_token');
      ensureSession(false);
    };
    window.addEventListener('rfs:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('rfs:unauthorized', handleUnauthorized);
  }, [ensureSession]);

  return (
    <AuthContext.Provider value={{ user, loading, error, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
