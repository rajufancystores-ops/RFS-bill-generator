import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Navigate, useNavigate } from 'react-router-dom';
import { Lock, User } from 'lucide-react';
import rfsLogo from '../assets/rfs-logo.png';
import { useAuth } from '../hooks/useAuth';

interface LoginForm {
  username: string;
  password: string;
}

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { isSubmitting },
  } = useForm<LoginForm>();

  if (user) {
    return <Navigate to="/" replace />;
  }

  const onSubmit = async (values: LoginForm) => {
    setError(null);
    try {
      await login(values.username, values.password);
      navigate('/', { replace: true });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid username or password');
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F1E6] p-4">
      <div className="w-full max-w-md rounded-3xl border border-[#DFD2B8] bg-[#FDF9F0] p-8 shadow-xl">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-20 w-20 items-center justify-center rounded-2xl border border-[#C99E38]/40 bg-white p-2.5 shadow-sm">
            <img src={rfsLogo} alt="RFS Logo" className="h-full w-full object-contain" />
          </div>
          <h1 className="mt-4 font-serifDisplay text-3xl font-bold text-[#1D1D1D]">
            Raju Fancy Stores
          </h1>
          <p className="mt-1 text-xs font-semibold tracking-[0.22em] text-[#8E6D20]">
            RETAIL &amp; WHOLESALE GOODS
          </p>
          <div className="mt-3 rounded-full border border-[#DFD2B8] bg-[#F9F1DF] px-4 py-1 text-xs font-medium text-[#52493A]">
            Invoice Management Portal
          </div>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="mt-7 space-y-4">
          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Username
            </label>
            <div className="relative">
              <User className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#8A7D65]" />
              <input
                type="text"
                autoComplete="username"
                placeholder="Enter admin username"
                className="rfs-input pl-10"
                {...register('username', { required: true })}
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[#5C503C]">
              Password
            </label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#8A7D65]" />
              <input
                type="password"
                autoComplete="current-password"
                placeholder="Enter password"
                className="rfs-input pl-10"
                {...register('password', { required: true })}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="rfs-btn-dark mt-2 w-full py-3 text-base"
          >
            {isSubmitting ? 'Signing In...' : 'Sign In to RFS Billing'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-[#7D715B]">
          Contact: 9490049030 | 8885022707
        </p>
      </div>
    </div>
  );
}
