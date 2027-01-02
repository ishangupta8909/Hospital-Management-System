import { useState } from 'react';

import {
  Home,
  LayoutDashboard,
  LogOut,
  Stethoscope,
  BedDouble,
} from 'lucide-react';

import {
  Link,
  NavLink,
  Outlet,
} from 'react-router-dom';

import { api } from '../api/client';


interface LayoutProps {
  clinicName: string;
  onLogout: () => void;
}


export function Layout({
  clinicName,
  onLogout,
}: LayoutProps) {

  const [loggingOut, setLoggingOut] = useState(false);
  const [error, setError] = useState('');


  const handleLogout = async () => {

    setLoggingOut(true);
    setError('');

    try {

      await api.logout();

      onLogout();

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : 'Sign out failed. Please try again.',
      );

    } finally {

      setLoggingOut(false);
    }
  };


  return (
    <div className="flex min-h-screen flex-col
      bg-slate-50 md:flex-row">

      {/* Staff navigation */}

      <aside className="flex shrink-0 flex-col
        bg-brand-900 text-slate-100 md:w-64">

        <div className="border-b border-white/10 px-5 py-4">

          <Link to="/staff">

            <div className="text-lg font-bold text-white">
              {clinicName}
            </div>

            <div className="text-xs text-brand-100">
              Staff Portal
            </div>

          </Link>

        </div>

        <nav className="flex-1 space-y-2 p-3">

          <NavLink
            to="/staff"
            end
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg
              px-3 py-2.5 text-sm font-medium ${
                isActive
                  ? 'bg-white/15 text-white'
                  : 'text-slate-300 hover:bg-white/10'
              }`
            }
          >
            <LayoutDashboard className="h-5 w-5" />
            Staff Home
          </NavLink>

          <NavLink
            to="/staff/doctors"
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg
              px-3 py-2.5 text-sm font-medium ${
                isActive
                  ? 'bg-white/15 text-white'
                  : 'text-slate-300 hover:bg-white/10'
              }`
            }
          >
            <Stethoscope className="h-5 w-5" />
            Doctors &amp; Schedules
          </NavLink>

          <NavLink
            to="/staff/wards"
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg
              px-3 py-2.5 text-sm font-medium ${
                isActive
                  ? 'bg-white/15 text-white'
                  : 'text-slate-300 hover:bg-white/10'
              }`
            }
          >
            <BedDouble className="h-5 w-5" />
            Wards &amp; Beds
          </NavLink>

          <Link
            to="/"
            className="flex items-center gap-3 rounded-lg
              px-3 py-2.5 text-sm text-slate-300
              hover:bg-white/10"
          >
            <Home className="h-5 w-5" />
            Public Home
          </Link>

        </nav>

        <div className="border-t border-white/10 p-3">

          <button
            type="button"
            onClick={handleLogout}
            disabled={loggingOut}
            className="flex w-full items-center gap-3
              rounded-lg px-3 py-2 text-sm
              text-rose-200 hover:bg-rose-500/20
              disabled:opacity-50"
          >
            <LogOut className="h-4 w-4" />

            {loggingOut ? 'Signing out...' : 'Sign Out'}

          </button>

        </div>

      </aside>


      {/* Main staff portal */}

      <div className="flex min-w-0 flex-1 flex-col">

        <header className="border-b border-slate-200
          bg-white px-6 py-4">

          <span className="font-semibold text-slate-700">
            {clinicName}
          </span>

        </header>

        <main className="mx-auto w-full max-w-7xl
          flex-1 p-6">

          {error && (
            <p
              role="alert"
              className="mb-4 rounded-lg border border-rose-200
                bg-rose-50 p-3 text-sm text-rose-700"
            >
              {error}
            </p>
          )}

          <Outlet />

        </main>

      </div>
    </div>
  );
}
