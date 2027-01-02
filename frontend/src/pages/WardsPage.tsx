import { Plus } from "lucide-react";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from 'react-router-dom';
import { api } from "../api/client";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import type { BedStatus, Ward } from "../types";

const BED_TILE_COLORS: Record<BedStatus, string> = {
  Available: "border-emerald-200 bg-emerald-50/70",
  Occupied: "border-rose-200 bg-rose-50/70",
};

export function WardsPage() {
  const [wards, setWards] = useState<Ward[]>([]);
  const [error, setError] = useState("");
  const [showWardModal, setShowWardModal] = useState(false);
  const [showBedModal, setShowBedModal] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");

  const [wardForm, setWardForm] = useState({
    name: "",
    ward_type: "General",
    floor: "Ground Floor",
    daily_rate: "",
  });
  const [bedForm, setBedForm] = useState({
    ward_id: "",
    room_no: "",
    bed_label: "",
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await api.getWards();

      setWards(data);

      setBedForm((previous) => ({
        ...previous,

        ward_id: data.some((ward) => String(ward.id) === previous.ward_id)
          ? previous.ward_id
          : String(data[0]?.id ?? ""),
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load wards.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreateWard = async (event: FormEvent) => {
    event.preventDefault();

    if (saving) return;

    setSaving(true);
    setFormError('');

    try {
      await api.createWard({
        name: wardForm.name.trim(),
        ward_type: wardForm.ward_type.trim(),
        floor: wardForm.floor.trim(),
        daily_rate:
          wardForm.daily_rate === ''
            ? null
            : Number(wardForm.daily_rate),
      });

      setWardForm({
        name: '',
        ward_type: 'General',
        floor: 'Ground Floor',
        daily_rate: '',
      });

      setShowWardModal(false);
      await load();
    } catch (err) {
      setFormError(
        err instanceof Error
          ? err.message
          : 'Could not create ward.',
      );
    } finally {
      setSaving(false);
    }
  };

  const handleCreateBed = async (e: FormEvent) => {
    e.preventDefault();
    if (saving) return;

    setSaving(true);
    setFormError("");
    try {
      await api.createBed({
        ward_id: Number(bedForm.ward_id),
        room_no: bedForm.room_no,
        bed_label: bedForm.bed_label,
      });
      setBedForm((b) => ({ ...b, room_no: "", bed_label: "" }));
      setShowBedModal(false);
      await load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create bed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Wards, Rooms &amp; Beds
          </h1>
          <p className="text-sm text-slate-500">
            View registered wards and current bed availability.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => {
              setFormError("");
              setShowWardModal(true);
            }}
            className="btn-secondary text-xs"
          >
            <Plus className="h-4 w-4" /> Add Ward
          </button>
          <button
            type="button"
            onClick={() => {
              setFormError("");
              setShowBedModal(true);
            }}
            disabled={loading || wards.length === 0}
            className="btn-primary text-xs"
          >
            <Plus className="h-4 w-4" /> Add Bed
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading && (
        <p className="py-6 text-center text-sm text-slate-500">
          Loading wards...
        </p>
      )}

      {!loading && !error && wards.length === 0 && (
        <p className="py-6 text-center text-sm text-slate-500">
          No wards have been registered.
        </p>
      )}

      <div className="space-y-5">
        {wards.map((ward) => {
          const free = ward.beds.filter((b) => b.status === "Available").length;
          return (
            <section key={ward.id} className="card p-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    {ward.name}
                  </h2>
                  <p className="text-xs text-slate-500">
                    {ward.ward_type} · {ward.floor}
                    {ward.daily_rate != null
                      ? ` · Rate: ${ward.daily_rate}/day`
                      : ""}
                  </p>
                </div>
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                  {free} / {ward.beds.length} Available
                </span>
              </div>

              {ward.beds.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No beds added to this ward yet.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                  {ward.beds.map((bed) => (
                    <div
                      key={bed.id}
                      className={`rounded-xl border p-3.5 ${BED_TILE_COLORS[bed.status]}`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-sm font-bold text-slate-900">
                            {bed.room_no}-{bed.bed_label}
                          </div>
                          <div className="mt-1">
                            <StatusBadge status={bed.status} />
                          </div>
                        </div>
                      </div>

                      {bed.current_admission_id &&
                        bed.current_patient_name && (
                          <p className="mt-3 truncate text-xs text-slate-700">
                            Patient:{" "}
                            <Link
                              to={`/staff/admissions/${bed.current_admission_id}`}
                              className="font-medium text-brand-700 hover:underline"
                            >
                              {bed.current_patient_name}
                            </Link>
                          </p>
                        )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          );
        })}
      </div>

      {/* Add Ward Modal */}
      <Modal
        open={showWardModal}
        title="Add New Ward"
        onClose={() => {
          if (!saving) {
            setShowWardModal(false);
          }
        }}
      >
        <form onSubmit={handleCreateWard} className="space-y-4">
          <div>
            <label htmlFor="ward-name" className="field-label">
              Ward Name *
            </label>
            <input
              id="ward-name"
              required
              className="field-input"
              value={wardForm.name}
              onChange={(e) =>
                setWardForm((w) => ({ ...w, name: e.target.value }))
              }
              placeholder="e.g., Maternity Ward"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="ward-type" className="field-label">
                Type
              </label>
              <select
                id="ward-type"
                className="field-input"
                value={wardForm.ward_type}
                onChange={(e) =>
                  setWardForm((w) => ({ ...w, ward_type: e.target.value }))
                }
              >
                <option value="General">General</option>
                <option value="Semi-Private">Semi-Private</option>
                <option value="Private">Private</option>
                <option value="ICU">ICU</option>
              </select>
            </div>
            <div>
              <label htmlFor="ward-floor" className="field-label">
                Floor
              </label>
              <input
                id="ward-floor"
                className="field-input"
                value={wardForm.floor}
                onChange={(e) =>
                  setWardForm((w) => ({ ...w, floor: e.target.value }))
                }
              />
            </div>
          </div>
          <div>
            <label htmlFor="ward-daily-rate" className="field-label">
              Daily Rate (Optional)
            </label>
            <input
              id="ward-daily-rate"
              type="number"
              min={0}
              max={99999999.99}
              step="0.01"
              className="field-input"
              value={wardForm.daily_rate}
              onChange={(e) =>
                setWardForm((w) => ({ ...w, daily_rate: e.target.value }))
              }
            />
          </div>
          {formError && (
            <div
              role="alert"
              className="rounded-lg border border-rose-200
                bg-rose-50 p-3 text-sm text-rose-700"
            >
              {formError}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              disabled={saving}
              onClick={() => setShowWardModal(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Creating...' : 'Create Ward'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Bed Modal */}
      <Modal
        open={showBedModal}
        title="Add New Bed"
        onClose={() => {
          if (!saving) {
            setShowBedModal(false);
          }
        }}
      >
        <form onSubmit={handleCreateBed} className="space-y-4">
          <div>
            <label htmlFor="bed-ward" className="field-label">
              Ward *
            </label>
            <select
              id="bed-ward"
              required
              className="field-input"
              value={bedForm.ward_id}
              onChange={(e) =>
                setBedForm((b) => ({ ...b, ward_id: e.target.value }))
              }
            >
              {wards.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="bed-room-number" className="field-label">
                Room No. *
              </label>
              <input
                id="bed-room-number"
                required
                className="field-input"
                value={bedForm.room_no}
                onChange={(e) =>
                  setBedForm((b) => ({ ...b, room_no: e.target.value }))
                }
                placeholder="e.g., 204"
              />
            </div>
            <div>
              <label htmlFor="bed-label" className="field-label">
                Bed Label *
              </label>
              <input
                id="bed-label"
                required
                className="field-input"
                value={bedForm.bed_label}
                onChange={(e) =>
                  setBedForm((b) => ({ ...b, bed_label: e.target.value }))
                }
                placeholder="e.g., A"
              />
            </div>
          </div>
          {formError && (
            <div
              role="alert"
              className="rounded-lg border border-rose-200
                bg-rose-50 p-3 text-sm text-rose-700"
            >
              {formError}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              disabled={saving}
              onClick={() => setShowBedModal(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Creating...' : 'Add Bed'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
