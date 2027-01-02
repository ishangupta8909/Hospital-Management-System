import { Edit3, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import {
  DAY_LABELS,
  type Department,
  type Doctor,
  type DoctorSchedule,
  type DoctorStatus,
} from "../types";

const STATUS_OPTIONS: DoctorStatus[] = [
  "Available",
  "In Consultation",
  "On Leave",
];

export function DoctorsPage() {
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Doctor | null>(null);
  const [newDeptName, setNewDeptName] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");

  const [form, setForm] = useState({
    full_name: "",
    specialization: "",
    qualification: "",
    registration_no: "",
    phone: "",
    consultation_fee: "",
    department_id: "",
    status: "Available" as DoctorStatus,
  });
  const [schedules, setSchedules] = useState<DoctorSchedule[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [docs, depts] = await Promise.all([
        api.getDoctors(),
        api.getDepartments(),
      ]);

      setDoctors(docs);
      setDepartments(depts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load doctors");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const openCreate = () => {
    setSaveError("");
    setEditing(null);
    setForm({
      full_name: "",
      specialization: "",
      qualification: "",
      registration_no: "",
      phone: "",
      consultation_fee: "",
      department_id: String(
        departments.find((department) => department.is_active)?.id ?? ''
      ),
      status: "Available",
    });
    setSchedules([
      {
        day_of_week: 0,
        start_time: "09:30",
        end_time: "13:00",
        notes: "Morning OPD",
      },
    ]);
    setModalOpen(true);
  };

  const openEdit = (d: Doctor) => {
    setSaveError("");
    setEditing(d);
    setForm({
      full_name: d.full_name,
      specialization: d.specialization,
      qualification: d.qualification,
      registration_no: d.registration_no,
      phone: d.phone,
      consultation_fee:
        d.consultation_fee != null ? String(d.consultation_fee) : "",
      department_id: String(d.department_id),
      status: d.status,
    });
    setSchedules(
      d.schedules.map((s) => ({
        day_of_week: s.day_of_week,
        start_time: s.start_time,
        end_time: s.end_time,
        notes: s.notes,
      })),
    );
    setModalOpen(true);
  };

  const handleSave = async (event: FormEvent) => {
    event.preventDefault();

    if (saving) return;

    setSaveError("");

    const payload = {
      full_name: form.full_name.trim(),
      specialization: form.specialization.trim(),
      qualification: form.qualification.trim(),
      registration_no: form.registration_no.trim(),
      phone: form.phone.trim(),

      consultation_fee:
        form.consultation_fee === "" ? null : Number(form.consultation_fee),

      department_id: Number(form.department_id),

      status: form.status,

      schedules,
    };

    if (!payload.department_id) {
      setSaveError("Please select a department.");
      return;
    }

    setSaving(true);

    try {
      if (editing) {
        await api.updateDoctor(editing.id, payload);
      } else {
        await api.createDoctor(payload);
      }

      setModalOpen(false);

      await load();
    } catch (err) {
      setSaveError(
        err instanceof Error ? err.message : "Failed to save doctor.",
      );
    } finally {
      setSaving(false);
    }
  };

  const handleStatusToggle = async (doctorId: number, status: DoctorStatus) => {
    try {
      const updated = await api.updateDoctorStatus(doctorId, status);
      setDoctors((prev) => prev.map((d) => (d.id === doctorId ? updated : d)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed");
    }
  };

  const handleAddDepartment = async (e: FormEvent) => {
    e.preventDefault();
    if (!newDeptName.trim()) return;
    try {
      await api.createDepartment(newDeptName.trim());
      setNewDeptName("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add department");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Doctors &amp; Availability
          </h1>
          <p className="text-sm text-slate-500">
            Toggle live doctor status and manage weekly shift schedules.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreate}
          disabled={!departments.some((d) => d.is_active)}
          className="btn-primary text-xs"
        >
          <Plus className="h-4 w-4" /> Add Doctor
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <p className="py-10 text-center text-sm text-slate-500">
          Loading doctors...
        </p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {doctors.map((d) => (
            <div key={d.id} className="card p-5 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    {d.full_name}
                  </h2>
                  <p className="text-xs text-slate-500">
                    {d.specialization} · {d.department_name}
                  </p>
                  {d.qualification && (
                    <p className="mt-0.5 text-xs text-slate-400">
                      {d.qualification}
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={d.status} />
                  <button
                    type="button"
                    onClick={() => openEdit(d)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    aria-label="Edit doctor"
                  >
                    <Edit3 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {STATUS_OPTIONS.map((st) => (
                  <button
                    key={st}
                    aria-pressed={d.status === st}
                    type="button"
                    onClick={() => handleStatusToggle(d.id, st)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      d.status === st
                        ? "bg-brand-700 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>

              <div className="border-t border-slate-100 pt-3">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Weekly Schedule
                </div>
                {d.schedules.length === 0 ? (
                  <p className="mt-1 text-xs text-slate-400">
                    No shift slots configured.
                  </p>
                ) : (
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {d.schedules.map((s, idx) => (
                      <span
                        key={idx}
                        className="rounded-md bg-slate-50 px-2 py-1 text-[11px] text-slate-700 ring-1 ring-slate-200"
                      >
                        <strong>{DAY_LABELS[s.day_of_week]}</strong>{" "}
                        {s.start_time}–{s.end_time}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Quick Department Add */}
      <form
        onSubmit={handleAddDepartment}
        className="card flex flex-wrap items-end gap-3 p-4"
      >
        <div className="flex-1 min-w-[200px]">
          <label htmlFor="new-department" className="field-label">
            Add New Department
          </label>
          <input
            id="new-department"
            className="field-input !py-2 text-xs"
            value={newDeptName}
            onChange={(e) => setNewDeptName(e.target.value)}
            placeholder="e.g., Dermatology, ENT, Cardiology"
          />
        </div>
        <button type="submit" className="btn-secondary !py-2 text-xs">
          + Add Department
        </button>
      </form>

      {/* Doctor Create/Edit Modal */}
      <Modal
        open={modalOpen}
        title={editing ? `Edit ${editing.full_name}` : "Add New Doctor"}
        onClose={() => {
          if (!saving) {
            setModalOpen(false);
          }
        }}
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="doctor-full-name" className="field-label">
                Full Name *
              </label>
              <input
                id="doctor-full-name"
                required
                maxLength={160}
                className="field-input"
                value={form.full_name}
                onChange={(e) =>
                  setForm((f) => ({ ...f, full_name: e.target.value }))
                }
              />
            </div>
            <div>
              <label htmlFor="doctor-department" className="field-label">
                Department *
              </label>
              <select
                id="doctor-department"
                required
                className="field-input"
                value={form.department_id}
                onChange={(e) =>
                  setForm((f) => ({ ...f, department_id: e.target.value }))
                }
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="doctor-specialization" className="field-label">
                Specialization *
              </label>
              <input
                id="doctor-specialization"
                required
                className="field-input"
                value={form.specialization}
                onChange={(e) =>
                  setForm((f) => ({ ...f, specialization: e.target.value }))
                }
              />
            </div>
            <div>
              <label htmlFor="doctor-qualification" className="field-label">
                Qualification
              </label>
              <input
                id="doctor-qualification"
                className="field-input"
                value={form.qualification}
                onChange={(e) =>
                  setForm((f) => ({ ...f, qualification: e.target.value }))
                }
              />
            </div>
            <div>
              <label htmlFor="doctor-registration" className="field-label">
                Registration No.
              </label>
              <input
                id="doctor-registration"
                className="field-input"
                value={form.registration_no}
                onChange={(e) =>
                  setForm((f) => ({ ...f, registration_no: e.target.value }))
                }
              />
            </div>
            <div>
              <label htmlFor="doctor-phone" className="field-label">
                Phone
              </label>
              <input
                id="doctor-phone"
                className="field-input"
                value={form.phone}
                onChange={(e) =>
                  setForm((f) => ({ ...f, phone: e.target.value }))
                }
              />
            </div>
            <div>
              <label
                className="field-label"
                htmlFor="consultation-fee"
              >
                Consultation Fee (₹)
              </label>

              <input
                id="consultation-fee"
                type="number"
                min={0}
                max={99999999.99}
                step="0.01"
                className="field-input"
                value={form.consultation_fee}
                onChange={(event) =>
                  setForm((previous) => ({
                    ...previous,
                    consultation_fee: event.target.value,
                  }))
                }
              />
            </div>
            <div>
              <label htmlFor="doctor-status" className="field-label">
                Current Status
              </label>
              <select
                id="doctor-status"
                className="field-input"
                value={form.status}
                onChange={(e) =>
                  setForm((f) => ({
                    ...f,
                    status: e.target.value as DoctorStatus,
                  }))
                }
              >
                {STATUS_OPTIONS.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="field-label !mb-0">Weekly Shift Slots</span>
              <button
                type="button"
                onClick={() =>
                  setSchedules((prev) => [
                    ...prev,
                    {
                      day_of_week: 0,
                      start_time: "09:30",
                      end_time: "13:00",
                      notes: "",
                    },
                  ])
                }
                className="text-xs font-semibold text-brand-700 hover:underline"
              >
                + Add Slot
              </button>
            </div>
            <div className="space-y-2">
              {schedules.map((s, idx) => (
                <div key={idx} className="grid grid-cols-12 items-center gap-2">
                  <select
                    aria-label={`Slot ${idx + 1} day`}
                    className="field-input col-span-3 !py-1.5 text-xs"
                    value={s.day_of_week}
                    onChange={(e) =>
                      setSchedules((prev) =>
                        prev.map((row, i) =>
                          i === idx
                            ? { ...row, day_of_week: Number(e.target.value) }
                            : row,
                        ),
                      )
                    }
                  >
                    {DAY_LABELS.map((label, di) => (
                      <option key={label} value={di}>
                        {label}
                      </option>
                    ))}
                  </select>
                  <input
                    type="time"
                    required
                    aria-label={`Slot ${idx + 1} start time`}
                    className="field-input col-span-3 !py-1.5 text-xs"
                    value={s.start_time}
                    onChange={(e) =>
                      setSchedules((prev) =>
                        prev.map((row, i) =>
                          i === idx
                            ? { ...row, start_time: e.target.value }
                            : row,
                        ),
                      )
                    }
                  />
                  <input
                    type="time"
                    required
                    aria-label={`Slot ${idx + 1} end time`}
                    className="field-input col-span-3 !py-1.5 text-xs"
                    value={s.end_time}
                    onChange={(e) =>
                      setSchedules((prev) =>
                        prev.map((row, i) =>
                          i === idx
                            ? { ...row, end_time: e.target.value }
                            : row,
                        ),
                      )
                    }
                  />
                  <button
                    type="button"
                    onClick={() =>
                      setSchedules((prev) => prev.filter((_, i) => i !== idx))
                    }
                    className="col-span-3 flex justify-center rounded-lg p-1.5 text-rose-500 hover:bg-rose-50"
                    aria-label="Remove slot"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                  <input
                    type="text"
                    maxLength={120}
                    aria-label={`Slot ${idx + 1} notes`}
                    placeholder="Schedule notes"
                    className="field-input col-span-12 !py-1.5 text-xs"
                    value={s.notes}
                    onChange={(event) =>
                      setSchedules((previous) =>
                        previous.map((row, index) =>
                          index === idx
                            ? { ...row, notes: event.target.value }
                            : row,
                        ),
                      )
                    }
                  />
                </div>
              ))}
            </div>
          </div>

          {saveError && (
            <div
              role="alert"
              className="rounded-lg border border-rose-200
                bg-rose-50 p-3 text-sm text-rose-700"
            >
              {saveError}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              disabled={saving}
              onClick={() => setModalOpen(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving
                ? "Saving..."
                : editing
                  ? "Save Changes"
                  : "Create Doctor"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
