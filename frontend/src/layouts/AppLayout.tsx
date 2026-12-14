import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Cloud,
  FilePlus2,
  History,
  KeyRound,
  LayoutDashboard,
  Lock,
  Menu,
  Package,
  X,
} from 'lucide-react';
import rfsLogo from '../assets/rfs-logo.png';
import { ChangePinModal } from '../components/ChangePinModal';
import { useAuth } from '../hooks/useAuth';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/invoices/new', label: 'New Estimation', icon: FilePlus2 },
  { to: '/invoices', label: 'Bill History', icon: History, end: true },
  { to: '/products', label: 'Product Catalogue', icon: Package },
  { to: '/drive', label: 'Google Drive Sync', icon: Cloud },
];

export function AppLayout() {
  const { user, lockApp } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [pinModalOpen, setPinModalOpen] = useState(false);

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[#1D1D1D] text-white">
      <div>
        <div className="flex items-center gap-3 border-b border-[#C99E38]/30 px-5 py-5">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#FDF9F0] p-1.5">
            <img src={rfsLogo} alt="RFS Logo" className="h-full w-full object-contain" />
          </div>
          <div>
            <div className="font-serifDisplay text-lg font-bold leading-tight text-white">
              Raju Fancy Stores
            </div>
            <div className="text-[11px] font-medium tracking-widest text-[#E3C778]">
              RFS BILLING
            </div>
          </div>
        </div>

        <nav className="mt-4 space-y-1.5 px-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? 'border border-[#C99E38]/70 bg-[#C99E38]/15 text-[#F4D88A]'
                      : 'text-stone-300 hover:bg-white/5 hover:text-white'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="space-y-2.5 border-t border-[#C99E38]/25 p-4">
        <div className="rounded-xl border border-white/10 bg-white/5 px-3 py-2.5 text-xs">
          <div className="text-stone-400">Shop Owner Console</div>
          <div className="mt-0.5 font-semibold text-white">{user?.username || 'admin'}</div>
          <div className="mt-1.5 flex items-center gap-1.5">
            <span
              className={`h-2 w-2 rounded-full ${
                user?.google_drive_connected ? 'bg-emerald-400' : 'bg-amber-400'
              }`}
            />
            <span className="text-[11px] text-stone-300">
              {user?.google_drive_connected ? 'Drive Connected' : 'Drive Not Connected'}
            </span>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => {
              setMobileOpen(false);
              setPinModalOpen(true);
            }}
            className="flex items-center justify-center gap-1.5 rounded-xl border border-white/15 px-2.5 py-2 text-xs font-semibold text-stone-200 transition hover:border-[#C99E38]/60 hover:bg-white/10"
          >
            <KeyRound className="h-3.5 w-3.5" />
            Change PIN
          </button>
          <button
            type="button"
            onClick={() => {
              setMobileOpen(false);
              lockApp();
            }}
            className="flex items-center justify-center gap-1.5 rounded-xl border border-white/15 px-2.5 py-2 text-xs font-semibold text-stone-200 transition hover:border-[#C99E38]/60 hover:bg-white/10"
          >
            <Lock className="h-3.5 w-3.5" />
            Lock App
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F6F1E6]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64 shrink-0">{sidebarContent}</div>
          <div
            className="flex-1 bg-black/50"
            onClick={() => setMobileOpen(false)}
          >
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="m-3 rounded-lg bg-white/90 p-2 text-[#1D1D1D]"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-2 border-b border-[#DFD2B8] bg-[#FDF9F0]/95 px-3 py-2.5 backdrop-blur-sm sm:px-6 sm:py-3">
          <div className="flex min-w-0 items-center gap-2.5 sm:gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="shrink-0 rounded-xl border border-[#D4C3A1] p-2 text-[#1D1D1D] lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="truncate font-serifDisplay text-base font-bold text-[#1D1D1D] sm:text-lg">
                Raju Fancy Stores (RFS)
              </div>
              <div className="hidden text-xs text-[#6B5F49] sm:block">
                Retail &amp; Wholesale Goods • 9490049030 | 8885022707
              </div>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <NavLink
              to="/drive"
              className={`hidden items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium md:inline-flex ${
                user?.google_drive_connected
                  ? 'border-emerald-300 bg-emerald-50 text-emerald-800'
                  : 'border-[#D4C3A1] bg-white text-[#6B5F49] hover:border-[#C99E38]'
              }`}
            >
              <Cloud className="h-3.5 w-3.5" />
              {user?.google_drive_connected ? 'Google Drive Active' : 'Connect Google Drive'}
            </NavLink>
            <button
              type="button"
              onClick={() => setPinModalOpen(true)}
              title="Change PIN"
              className="inline-flex items-center justify-center rounded-xl border border-[#D4C3A1] bg-white p-2 text-[#1D1D1D] hover:border-[#C99E38] lg:hidden"
            >
              <KeyRound className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={lockApp}
              title="Lock App"
              className="inline-flex items-center justify-center rounded-xl border border-[#D4C3A1] bg-white p-2 text-[#1D1D1D] hover:border-[#C99E38] lg:hidden"
            >
              <Lock className="h-4 w-4" />
            </button>
            <NavLink to="/invoices/new" className="rfs-btn-gold !px-3 !py-2 !text-xs sm:!px-4 sm:!text-sm">
              <FilePlus2 className="h-4 w-4" />
              <span className="hidden sm:inline">New Estimation</span>
              <span className="sm:hidden">New Bill</span>
            </NavLink>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-3 sm:p-5 lg:p-6">
          <Outlet />
        </main>
      </div>

      <ChangePinModal open={pinModalOpen} onClose={() => setPinModalOpen(false)} />
    </div>
  );
}
