import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi } from '../services/api';
import type { User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  loginWithPin: (pin: string) => Promise<void>;
  lockApp: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const checkSession = useCallback(async (showSpinner = true) => {
    if (showSpinner) {
      setLoading(true);
    }
    const token = localStorage.getItem('rfs_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await authApi.me();
      setUser(me);
    } catch {
      localStorage.removeItem('rfs_access_token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshUser = useCallback(async () => {
    await checkSession(false);
  }, [checkSession]);

  useEffect(() => {
    checkSession(true);
    const handleUnauthorized = () => {
      localStorage.removeItem('rfs_access_token');
      setUser(null);
    };
    window.addEventListener('rfs:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('rfs:unauthorized', handleUnauthorized);
  }, [checkSession]);

  const loginWithPin = async (pin: string) => {
    const res = await authApi.pinLogin(pin);
    localStorage.setItem('rfs_access_token', res.access_token);
    setUser(res.user);
  };

  const lockApp = async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore network failure while locking
    } finally {
      localStorage.removeItem('rfs_access_token');
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, loginWithPin, lockApp, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
