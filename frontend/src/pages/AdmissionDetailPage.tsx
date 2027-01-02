import { ArrowLeft, Check, X } from "lucide-react";
import { type FormEvent, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, formatDateTime } from "../api/client";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import type { AdmissionDetail, Bed, Doctor, MovementAction } from "../types";

export function AdmissionDetailPage() {
  const { id } = useParams();

  const admissionId = Number(id);

  const [adm, setAdm] = useState<AdmissionDetail | null>(null);

  const [doctors, setDoctors] = useState<Doctor[]>([]);

  const [availableBeds, setAvailableBeds] = useState<Bed[]>([]);

  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);

  // Approval form

  const [approveDoctorId, setApproveDoctorId] = useState("");

  const [approveBedId, setApproveBedId] = useState("");

  const [approveNotes, setApproveNotes] = useState("");

  // Rejection form

  const [showReject, setShowReject] = useState(false);

  const [rejectReason, setRejectReason] = useState("");

  // Patient movement form

  const [movementNotes, setMovementNotes] = useState("");

  useEffect(() => {
    let cancelled = false;

    setAdm(null);
    setError("");
    setActionError("");
    setDoctors([]);
    setAvailableBeds([]);
    setApproveDoctorId("");
    setApproveBedId("");
    setApproveNotes("");
    setShowReject(false);
    setRejectReason("");
    setMovementNotes("");

    const loadAdmission = async () => {
      if (!Number.isInteger(admissionId) || admissionId <= 0) {
        setError("Invalid admission ID.");
        return;
      }

      try {
        const detail = await api.getAdmission(admissionId);

        if (cancelled) return;

        setAdm(detail);

        if (detail.status !== "Pending") {
          return;
        }

        const [doctorList, bedList] = await Promise.all([
          api.getDoctors(),
          api.getBeds(true),
        ]);

        if (cancelled) return;

        setDoctors(doctorList);
        setAvailableBeds(bedList);

        const preferredDoctor = doctorList.find(
          (doctor) => doctor.id === detail.preferred_doctor_id,
        );

        if (preferredDoctor) {
          setApproveDoctorId(String(preferredDoctor.id));
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load admission details.",
          );
        }
      }
    };

    void loadAdmission();

    return () => {
      cancelled = true;
    };
  }, [admissionId]);

  const handleApprove = async (e: FormEvent) => {
    e.preventDefault();

    if (busy || !approveDoctorId || !approveBedId) {
      return;
    }

    setActionError("");
    setBusy(true);

    try {
      const updated = await api.approveAdmission(admissionId, {
        attending_doctor_id: Number(approveDoctorId),
        bed_id: Number(approveBedId),
        staff_notes: approveNotes.trim(),
      });

      setAdm(updated);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Approval failed.");

      // Refresh stale admission and bed information.
      try {
        const latest = await api.getAdmission(admissionId);
        setAdm(latest);

        if (latest.status === "Pending") {
          setAvailableBeds(await api.getBeds(true));
          setApproveBedId("");
        }
      } catch {
        // Retain the original error message.
      }
    } finally {
      setBusy(false);
    }
  };

  const closeReject = () => {
    if (busy) return;
    setActionError("");
    setShowReject(false);
  };

  const handleReject = async (e: FormEvent) => {
    e.preventDefault();

    if (busy) return;

    const reason = rejectReason.trim();

    if (reason.length < 2) {
      setActionError("Please enter a valid rejection reason.");
      return;
    }

    setBusy(true);
    setActionError("");

    try {
      const updated = await api.rejectAdmission(admissionId, reason);

      setAdm(updated);
      setShowReject(false);
      setRejectReason("");
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Failed to reject admission.",
      );
    } finally {
      setBusy(false);
    }
  };

  const handleAddMovement = async (e: FormEvent) => {
    e.preventDefault();

    if (busy || !adm || adm.status !== "Admitted" || !adm.presence_status) {
      return;
    }

    const eventType: MovementAction =
      adm.presence_status === "Temporarily Out" ? "Returned" : "Temp Out";

    setActionError("");
    setBusy(true);

    try {
      const updated = await api.addMovement(
        admissionId,
        eventType,
        movementNotes.trim(),
      );

      setAdm(updated);
      setMovementNotes("");
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Could not record patient movement.",
      );

      // Refresh in case another staff member already recorded a movement.
      try {
        const latest = await api.getAdmission(admissionId);

        if (latest.presence_status !== adm.presence_status) {
          setMovementNotes("");
        }

        setAdm(latest);
      } catch {
        // Retain the original error message.
      }
    } finally {
      setBusy(false);
    }
  };

  if (error) {
    return (
      <div className="space-y-3">
        <Link
          to="/staff/admissions"
          className="inline-flex items-center gap-1 text-sm text-brand-700 hover:underline"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Admissions
        </Link>
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
          {error}
        </div>
      </div>
    );
  }
  if (!adm) {
    return (
      <div className="py-12 text-center text-sm text-slate-500">
        Loading admission record...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/staff/admissions"
            className="inline-flex items-center gap-1 text-xs font-medium text-brand-700 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Admissions
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">
              {adm.patient.full_name}
            </h1>
            <StatusBadge status={adm.status} />
          </div>
          <p className="text-xs text-slate-500">
            {adm.admission_no} · UHID: {adm.patient.uhid} · Submitted{" "}
            {formatDateTime(adm.submitted_at)}
          </p>
        </div>
      </div>

      {!showReject && actionError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {actionError}
        </div>
      )}

      {/* Pending Approval Panel */}
      {adm.status === "Pending" && (
        <form
          onSubmit={handleApprove}
          className="card border-amber-200 bg-amber-50/50 p-5"
        >
          <h2 className="text-sm font-bold text-slate-900">
            Approve Admission &amp; Assign Bed
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            Confirm the doctor and bed assignment to mark the patient as
            admitted.
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="attending-doctor" className="field-label">
                Attending Doctor
              </label>
              <select
                id="attending-doctor"
                required
                className="field-input"
                value={approveDoctorId}
                onChange={(e) => setApproveDoctorId(e.target.value)}
              >
                <option value="">Select doctor</option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.full_name} ({d.status})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="assign-bed" className="field-label">
                Assign Bed
              </label>
              <select
                id="assign-bed"
                required
                className="field-input"
                value={approveBedId}
                onChange={(e) => setApproveBedId(e.target.value)}
              >
                <option value="">Select available bed</option>
                {availableBeds.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.ward_name} — {b.room_no}-{b.bed_label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="staff-notes" className="field-label">
                Staff Notes (Optional)
              </label>
              <input
                id="staff-notes"
                maxLength={2000}
                className="field-input"
                value={approveNotes}
                onChange={(e) => setApproveNotes(e.target.value)}
                placeholder="e.g., Original ID verified"
              />
            </div>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={busy || !approveDoctorId || !approveBedId}
              className="btn-primary text-xs"
            >
              <Check className="h-4 w-4" /> Approve &amp; Admit
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setActionError("");
                setShowReject(true);
              }}
              className="btn-danger text-xs"
            >
              <X className="h-4 w-4" /> Reject Request
            </button>
          </div>
        </form>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left 2 columns */}
        <div className="space-y-6 lg:col-span-2">
          <section className="card p-5">
            <h2 className="text-sm font-bold text-slate-900">
              Patient &amp; Emergency Contact
            </h2>
            <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">Gender / Blood Group</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.gender} · {adm.patient.blood_group || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Age / DOB</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.age_years ?? "—"} yrs{" "}
                  {adm.patient.date_of_birth
                    ? `(${adm.patient.date_of_birth})`
                    : ""}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Phone</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.phone}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Email</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.email || "—"}
                </dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs text-slate-500">Address</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.address}
                </dd>
              </div>
              <div className="sm:col-span-2 border-t border-slate-100 pt-3">
                <dt className="text-xs text-slate-500">Emergency Contact</dt>
                <dd className="font-medium text-slate-900">
                  {adm.patient.emergency_contact_name} (
                  {adm.patient.emergency_contact_relation}) —{" "}
                  {adm.patient.emergency_contact_phone}
                </dd>
              </div>
            </dl>
          </section>

          <section className="card p-5">
            <h2 className="text-sm font-bold text-slate-900">
              Clinical Details
            </h2>
            <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">Attending Doctor</dt>
                <dd className="font-semibold text-slate-900">
                  {adm.attending_doctor_name ||
                    (adm.preferred_doctor_name
                      ? `Pref: ${adm.preferred_doctor_name}`
                      : "Unassigned")}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Ward / Room / Bed</dt>
                <dd className="font-semibold text-slate-900">
                  {adm.bed_label
                    ? `${adm.ward_name} — Room ${adm.room_no}, Bed ${adm.bed_label}`
                    : adm.preferred_ward_name
                      ? `Pref: ${adm.preferred_ward_name}`
                      : "Unassigned"}
                </dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs text-slate-500">
                  Reason for Admission / Symptoms
                </dt>
                <dd className="mt-0.5 text-slate-800">
                  {adm.reason_for_visit}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Allergies</dt>
                <dd className="mt-0.5 font-medium text-rose-700">
                  {adm.allergies}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Current Medications</dt>
                <dd className="mt-0.5 text-slate-800">
                  {adm.current_medications}
                </dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-xs text-slate-500">Medical History</dt>
                <dd className="mt-0.5 text-slate-800">{adm.medical_history}</dd>
              </div>
            </dl>
          </section>
        </div>

        {/* Right column: Consent & Movement timeline */}
        <div className="space-y-6">
          <section className="card p-5">
            <h2 className="text-sm font-bold text-slate-900">Consent</h2>
            <p className="mt-1 text-xs text-slate-500">
              Consent given by{" "}
              <strong className="text-slate-700">{adm.signer_name}</strong> (
              {adm.signer_relation}) · {adm.consent_version}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Accepted on {formatDateTime(adm.consent_accepted_at)}
            </p>
          </section>

          <section className="card p-5">
            <h2 className="text-sm font-bold text-slate-900">Staff Notes</h2>
            <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-800">
              {adm.staff_notes || "No staff notes recorded."}
            </p>
          </section>

          <section className="card p-5">
            <h2 className="text-sm font-bold text-slate-900">
              Admission Activity
            </h2>

            {adm.status === "Admitted" && adm.presence_status && (
              <div className="mt-4 space-y-4 border-b border-slate-100 pb-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-medium text-slate-600">
                    Patient Presence
                  </span>
                  <StatusBadge status={adm.presence_status} />
                </div>

                <p className="text-xs text-slate-500">
                  The assigned bed remains reserved during temporary departures.
                </p>

                <form onSubmit={handleAddMovement} className="space-y-3">
                  <div>
                    <label htmlFor="movement-notes" className="field-label">
                      Movement Notes (Optional)
                    </label>
                    <textarea
                      id="movement-notes"
                      rows={3}
                      maxLength={1000}
                      className="field-input"
                      value={movementNotes}
                      onChange={(e) => setMovementNotes(e.target.value)}
                      placeholder="Reason for temporary departure or return"
                    />
                  </div>

                  <button
                    type="submit"
                    disabled={busy}
                    className={
                      adm.presence_status === "Temporarily Out"
                        ? "btn-primary w-full text-xs"
                        : "btn-secondary w-full text-xs"
                    }
                  >
                    {busy
                      ? "Recording..."
                      : adm.presence_status === "Temporarily Out"
                        ? "Record Return"
                        : "Record Temp Out"}
                  </button>
                </form>
              </div>
            )}

            <ol className="mt-4 space-y-3">
              {adm.movements.map((movement) => (
                <li
                  key={movement.id}
                  className="border-l-2 border-brand-200 pl-3 text-xs"
                >
                  <div className="font-semibold text-slate-900">
                    {movement.event_type}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {formatDateTime(movement.event_time)}
                  </div>
                  {movement.to_bed_label && (
                    <div className="mt-0.5 text-slate-600">
                      {movement.to_bed_label}
                    </div>
                  )}
                  {movement.notes && (
                    <div className="mt-0.5 text-slate-600">{movement.notes}</div>
                  )}
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>

      {/* Reject Modal */}
      <Modal
        open={showReject}
        title="Reject Admission Request"
        onClose={closeReject}
      >
        <form onSubmit={handleReject} className="space-y-4">
          <div>
            <label htmlFor="reject-reason" className="field-label">
              Reason
            </label>
            <textarea
              id="reject-reason"
              required
              minLength={2}
              maxLength={1000}
              disabled={busy}
              rows={3}
              className="field-input"
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              placeholder="Explain why this admission request is being declined or returned"
            />
          </div>
          {actionError && (
            <p role="alert" className="text-sm text-rose-700">
              {actionError}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={closeReject}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button type="submit" disabled={busy} className="btn-danger">
              Confirm Reject
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
