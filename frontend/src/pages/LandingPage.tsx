import { ClipboardList, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';

export function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col items-center
      justify-center bg-gradient-to-br from-brand-50
      via-white to-slate-100 px-4 py-12">

      <div className="w-full max-w-3xl text-center">

        <div className="mx-auto mb-5 flex h-14 w-14
          items-center justify-center rounded-2xl
          bg-brand-700 text-2xl font-bold text-white
          shadow-md">
          +
        </div>

        <h1 className="text-3xl font-extrabold
          tracking-tight text-slate-900 sm:text-4xl">
          Hospital Management System
        </h1>

        <p className="mt-2 text-sm text-slate-600 sm:text-base">
          Prinston Plainsboro Hospital
        </p>

        <div className="mt-10 grid gap-5 sm:grid-cols-2">

          <Link
            to="/admit"
            className="card group flex flex-col items-start
              p-7 text-left transition hover:-translate-y-0.5
              hover:border-brand-600 hover:shadow-md"
          >
            <div className="rounded-xl bg-brand-50
              p-3 text-brand-700">
              <ClipboardList className="h-6 w-6" />
            </div>

            <h2 className="mt-4 text-lg font-bold text-slate-900">
              Patient Admission
            </h2>

            <p className="mt-1.5 text-sm text-slate-600">
              Complete your hospital admission form.
            </p>

            <span className="mt-5 text-sm font-semibold
              text-brand-700 group-hover:underline">
              Start Admission →
            </span>

          </Link>

          <Link
            to="/staff"
            className="card group flex flex-col items-start
              p-7 text-left transition hover:-translate-y-0.5
              hover:border-brand-600 hover:shadow-md"
          >
            <div className="rounded-xl bg-brand-50
              p-3 text-brand-700">
              <ShieldCheck className="h-6 w-6" />
            </div>

            <h2 className="mt-4 text-lg font-bold text-slate-900">
              Staff Portal
            </h2>

            <p className="mt-1.5 text-sm text-slate-600">
              Secure access for hospital staff.
            </p>

            <span className="mt-5 text-sm font-semibold
              text-brand-700 group-hover:underline">
              Open Staff Portal →
            </span>

          </Link>
        </div>
      </div>
    </div>
  );
}