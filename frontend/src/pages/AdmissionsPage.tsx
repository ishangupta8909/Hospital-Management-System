import { Search } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, formatDateTime } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import type { AdmissionSummary } from '../types';

const TABS = [
  'All',
  'Pending',
  'Admitted',
  'Discharged',
  'Rejected',
  'Cancelled',
];

export function AdmissionsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialStatus = searchParams.get('status') || 'All';
  const [statusFilter, setStatusFilter] = useState(initialStatus);
  const [query, setQuery] = useState('');
  const [rows, setRows] = useState<AdmissionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;

    const timer = window.setTimeout(async () => {
      setLoading(true);
      setError('');

      try {
        const data = await api.getAdmissions(
          statusFilter,
          query,
        );

        if (!cancelled) {
          setRows(data);
        }
      } catch (err) {
        if (!cancelled) {
          setRows([]);

          setError(
            err instanceof Error
              ? err.message
              : 'Failed to load admissions',
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }, 200);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [statusFilter, query]);

  const handleTab = (tab: string) => {
    setStatusFilter(tab);
    setSearchParams(tab === 'All' ? {} : { status: tab });
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Admissions
          </h1>

          <p className="text-sm text-slate-500">
            Review patient requests, assign doctors and allocate beds.
          </p>
        </div>
        <a href="/admit" target="_blank" rel="noreferrer" className="btn-primary text-xs">
          + New Patient Form
        </a>
      </div>

      <div className="card p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {TABS.map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => handleTab(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  statusFilter === tab
                    ? 'bg-brand-700 text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              aria-label="Search admissions"
              maxLength={100}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, phone, UHID, ADM..."
              className="field-input !py-2 !pl-9 text-xs"
            />
          </div>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      )}

      <div className="card overflow-hidden">
        {loading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading records...</p>
        ) : rows.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No admissions found for this filter.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-semibold">Reference</th>
                  <th className="px-5 py-3 font-semibold">Patient</th>
                  <th className="px-5 py-3 font-semibold">Doctor</th>
                  <th className="px-5 py-3 font-semibold">Ward / Bed</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Submitted</th>
                  <th className="px-5 py-3 font-semibold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((a) => (
                  <tr key={a.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-slate-900">{a.admission_no}</div>
                      <div className="text-xs text-slate-400">{a.uhid}</div>
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-slate-900">{a.patient_name}</div>
                      <div className="text-xs text-slate-500">{a.patient_phone}</div>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-700">
                      {a.attending_doctor_name ?? (
                        <span className="text-slate-400">
                          {a.preferred_doctor_name ? `Pref: ${a.preferred_doctor_name}` : 'Unassigned'}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-700">
                      {a.bed_label ? (
                        <>
                          <span className="font-semibold">{a.bed_label}</span>
                          <div className="text-slate-400">{a.ward_name}</div>
                        </>
                      ) : (
                        <span className="text-slate-400">
                          {a.preferred_ward_name ? `Pref: ${a.preferred_ward_name}` : '—'}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={a.status} />
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-500 whitespace-nowrap">
                      {formatDateTime(a.submitted_at)}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link to={`/staff/admissions/${a.id}`} className="btn-secondary !px-3 !py-1.5 text-xs">
                        Open
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
