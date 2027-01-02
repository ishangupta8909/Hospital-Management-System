import {
  ArrowRight,
  BedDouble,
  CalendarDays,
  Clock,
  RefreshCw,
  Stethoscope,
  UserCheck,
  Users,
} from "lucide-react";

import { type ReactNode, useEffect, useState } from "react";

import { Link } from "react-router-dom";

import { api, formatDateTime } from "../api/client";

import { StatusBadge } from "../components/StatusBadge";

import type { DashboardSummary } from "../types";

// Reusable dashboard KPI card

interface KpiCardProps {
  title: string;
  value: number | string;
  icon: ReactNode;
  children?: ReactNode;
}

function KpiCard({ title, value, icon, children }: KpiCardProps) {
  return (
    <section aria-label={title} className="card p-5">
      <div className="flex items-center justify-between text-slate-500">
        <h2 className="text-xs font-semibold uppercase tracking-wide">
          {title}
        </h2>

        {icon}
      </div>

      <div className="mt-2 text-3xl font-extrabold text-slate-900">{value}</div>

      {children && (
        <div className="mt-2 text-xs text-slate-500">{children}</div>
      )}
    </section>
  );
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);

  const [error, setError] = useState("");

  const [loading, setLoading] = useState(true);

  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;

    api
      .getDashboard()

      .then((response) => {
        if (!cancelled) {
          setData(response);

          setError("");
        }
      })

      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to load dashboard",
          );
        }
      })

      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  const handleRefresh = () => {
    if (loading) return;

    setLoading(true);

    setError("");

    setRefreshKey((previous) => previous + 1);
  };

  return (
    <div className="space-y-6">
      {/* Dashboard header */}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Hospital Overview
          </h1>

          <p className="text-sm text-slate-500">
            Admissions, hospital capacity and patient activity.
          </p>
        </div>

        <button
          type="button"
          aria-label="Refresh dashboard"
          disabled={loading}
          onClick={handleRefresh}
          className="btn-secondary"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />

          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {/* Error state */}

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700"
        >
          {error}

          {data && (
            <p className="mt-1">
              Showing the previously loaded dashboard data.
            </p>
          )}
        </div>
      )}

      {/* Initial loading state */}

      {loading && !data && (
        <p role="status" className="py-12 text-center text-sm text-slate-500">
          Loading dashboard...
        </p>
      )}

      {data && (
        <>
          {/* KPI cards */}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <KpiCard
              title="Pending Admissions"
              value={data.pending_admissions}
              icon={<Clock className="h-5 w-5 text-amber-500" />}
            >
              <Link
                to="/staff/admissions?status=Pending"
                className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline"
              >
                Review queue
                <ArrowRight className="h-3 w-3" />
              </Link>
            </KpiCard>

            <KpiCard
              title="Currently Admitted"
              value={data.currently_admitted}
              icon={<UserCheck className="h-5 w-5 text-brand-600" />}
            >
              {data.temporarily_out} temporarily out
            </KpiCard>

            <KpiCard
              title="Available Beds"
              value={`${data.beds_available} / ${data.beds_total}`}
              icon={<BedDouble className="h-5 w-5 text-emerald-600" />}
            >
              <div
                role="progressbar"
                aria-label="Bed occupancy"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={data.bed_occupancy_pct}
                className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100"
              >
                <div
                  className="h-full rounded-full bg-brand-700"
                  style={{
                    width: `${data.bed_occupancy_pct}%`,
                  }}
                />
              </div>

              <p className="mt-2">
                {data.beds_occupied} occupied · {data.bed_occupancy_pct}%
                occupancy
              </p>

              <Link
                to="/staff/wards"
                className="mt-2 inline-flex items-center font-semibold text-brand-700 hover:underline"
              >
                View wards and beds
              </Link>
            </KpiCard>

            <KpiCard
              title="Doctors Available"
              value={`${data.doctors_available} / ${data.doctors_total}`}
              icon={<Stethoscope className="h-5 w-5 text-emerald-600" />}
            >
              <Link
                to="/staff/doctors"
                className="font-semibold text-brand-700 hover:underline"
              >
                Manage roster
              </Link>
            </KpiCard>

            <KpiCard
              title="Registered Patients"
              value={data.patients_total}
              icon={<Users className="h-5 w-5 text-brand-600" />}
            />

            <KpiCard
              title="Today's Registrations (UTC)"
              value={data.today_checkins}
              icon={<CalendarDays className="h-5 w-5 text-brand-600" />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Pending admission queue */}

            <section className="card overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
                <h2 className="text-sm font-bold text-slate-900">
                  Pending Admission Queue
                </h2>

                <Link
                  to="/staff/admissions?status=Pending"
                  className="text-xs font-semibold text-brand-700 hover:underline"
                >
                  View all
                </Link>
              </div>

              {data.pending_preview.length === 0 ? (
                <p className="p-6 text-center text-sm text-slate-500">
                  No pending admissions right now.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {data.pending_preview.map((admission) => (
                    <li
                      key={admission.id}
                      className="flex items-center justify-between gap-4 px-5 py-3.5 hover:bg-slate-50"
                    >
                      <div className="min-w-0">
                        <div className="truncate text-sm font-semibold text-slate-900">
                          {admission.patient_name}
                        </div>

                        <div className="text-xs text-slate-500">
                          {admission.admission_no}
                        </div>

                        <div className="text-xs text-slate-500">
                          {formatDateTime(admission.submitted_at)}
                        </div>
                      </div>

                      <Link
                        to={`/staff/admissions/${admission.id}`}
                        aria-label={`Review admission ${admission.admission_no}`}
                        className="btn-secondary shrink-0 text-xs"
                      >
                        Review
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Available doctor preview */}

            <section className="card overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
                <h2 className="text-sm font-bold text-slate-900">
                  Available Doctors
                </h2>

                <Link
                  to="/staff/doctors"
                  className="text-xs font-semibold text-brand-700 hover:underline"
                >
                  Update status
                </Link>
              </div>

              {data.available_doctors.length === 0 ? (
                <p className="p-6 text-center text-sm text-slate-500">
                  No doctors currently marked available.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {data.available_doctors.map((doctor) => (
                    <li
                      key={doctor.id}
                      className="flex items-center justify-between gap-3 px-5 py-3"
                    >
                      <div className="min-w-0">
                        <div className="truncate text-sm font-semibold text-slate-900">
                          {doctor.full_name}
                        </div>

                        <div className="truncate text-xs text-slate-500">
                          {doctor.specialization}

                          {" · "}

                          {doctor.department_name}
                        </div>
                      </div>

                      <StatusBadge status={doctor.status} />
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          {/* Recent patient activity */}

          <section className="card overflow-hidden">
            <div className="border-b border-slate-100 px-5 py-4">
              <h2 className="text-sm font-bold text-slate-900">
                Recent Patient Activity
              </h2>
            </div>

            {data.recent_movements.length === 0 ? (
              <p className="p-6 text-center text-sm text-slate-500">
                No patient activity logged yet.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Patient</th>

                      <th className="px-5 py-3">Event</th>

                      <th className="px-5 py-3">Time</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-slate-100">
                    {data.recent_movements.map((movement) => (
                      <tr key={movement.id} className="hover:bg-slate-50">
                        <td className="px-5 py-3">
                          <Link
                            to={`/staff/admissions/${movement.admission_id}`}
                            className="font-semibold text-brand-700 hover:underline"
                          >
                            {movement.patient_name}
                          </Link>

                          <div className="text-xs text-slate-400">
                            {movement.admission_no}
                          </div>
                        </td>

                        <td className="px-5 py-3">
                          <StatusBadge status={movement.event_type} />
                        </td>

                        <td className="whitespace-nowrap px-5 py-3 text-xs text-slate-500">
                          {formatDateTime(movement.event_time)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
