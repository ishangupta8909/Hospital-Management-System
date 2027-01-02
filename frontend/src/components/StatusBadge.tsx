interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  // Doctor
  Available: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  "In Consultation": "bg-amber-50 text-amber-700 ring-amber-200",
  "On Leave": "bg-slate-100 text-slate-600 ring-slate-200",
  // Bed
  Occupied: "bg-rose-50 text-rose-700 ring-rose-200",
  // Admission
  Pending: "bg-amber-50 text-amber-800 ring-amber-200",
  Admitted: "bg-brand-50 text-brand-700 ring-brand-100",
  Discharged: "bg-slate-100 text-slate-700 ring-slate-200",
  Rejected: "bg-rose-50 text-rose-700 ring-rose-200",
  Cancelled: "bg-slate-100 text-slate-600 ring-slate-200",
  // Patient presence
  "In Ward": "bg-emerald-50 text-emerald-700 ring-emerald-200",
  "Temporarily Out": "bg-amber-50 text-amber-700 ring-amber-200",
};

const DOT_MAP: Record<string, string> = {
  Available: "bg-emerald-500",
  "In Consultation": "bg-amber-500",
  "On Leave": "bg-slate-400",
  Occupied: "bg-rose-500",
  Pending: "bg-amber-500",
  Admitted: "bg-brand-600",
  Discharged: "bg-slate-500",
  Rejected: "bg-rose-500",
  Cancelled: "bg-slate-400",
  "In Ward": "bg-emerald-500",
  "Temporarily Out": "bg-amber-500",
};

export function StatusBadge({ status }: StatusBadgeProps) {
  const pill =
    STYLE_MAP[status] ?? "bg-slate-100 text-slate-700 ring-slate-200";
  const dot = DOT_MAP[status] ?? "bg-slate-400";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${pill}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {status}
    </span>
  );
}
