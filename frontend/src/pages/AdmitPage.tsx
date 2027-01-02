import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  RotateCcw,
  ShieldAlert,
} from "lucide-react";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import type { PublicAdmissionReceipt, PublicMetadata } from "../types";

const STEPS = [
  "Patient Details",
  "Emergency Contact",
  "Medical Info",
  "Doctor & Room",
  "Consent",
];

const INITIAL_FORM = {
  full_name: "",
  date_of_birth: "",
  age_years: "",
  gender: "Male",
  blood_group: "",
  phone: "",
  email: "",
  address: "",
  emergency_contact_name: "",
  emergency_contact_relation: "Spouse",
  emergency_contact_phone: "",
  reason_for_visit: "",
  allergies: "",
  medical_history: "",
  current_medications: "",
  preferred_doctor_id: "",
  preferred_ward_id: "",
  signer_name: "",
  signer_relation: "Self",
  consent_accepted: false,
};

export function AdmitPage() {
  const [meta, setMeta] = useState<PublicMetadata | null>(null);
  const [loadError, setLoadError] = useState("");
  const [step, setStep] = useState(0);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState<PublicAdmissionReceipt | null>(null);
  const [resetCountdown, setResetCountdown] = useState(45);

  useEffect(() => {
    api
      .getPublicMetadata()
      .then(setMeta)
      .catch((err) =>
        setLoadError(
          err instanceof Error ? err.message : "Unable to load clinic form.",
        ),
      );
  }, []);

  const handleStartNew = useCallback(() => {
    setForm(INITIAL_FORM);
    setStep(0);
    setError("");
    setReceipt(null);
    setResetCountdown(45);
    setMeta(null);
    setLoadError("");

    api
      .getPublicMetadata()
      .then(setMeta)
      .catch((err) =>
        setLoadError(
          err instanceof Error ? err.message : "Unable to load clinic form.",
        ),
      );
  }, []);

  // Reset the kiosk after 45 seconds to clear the previous patient’s receipt.
  useEffect(() => {
    if (!receipt) return;

    const countdownTimer = window.setInterval(() => {
      setResetCountdown((previous) => Math.max(0, previous - 1));
    }, 1000);

    const resetTimer = window.setTimeout(handleStartNew, 45000);

    return () => {
      window.clearInterval(countdownTimer);
      window.clearTimeout(resetTimer);
    };
  }, [receipt, handleStartNew]);

  const setField = <K extends keyof typeof INITIAL_FORM>(
    key: K,
    value: (typeof INITIAL_FORM)[K],
  ) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const validateStep = (s: number): string | null => {
    if (s === 0) {
      if (form.full_name.trim().length < 2)
        return "Please enter the patient full name.";
      if (form.age_years && (!/^\d{1,3}$/.test(form.age_years) || Number(form.age_years) > 130))
        return "Age must be a whole number between 0 and 130.";
      if (form.phone.trim().length < 6)
        return "Please enter a valid contact phone number.";
      if (form.address.trim().length < 5)
        return "Please enter the residential address.";
    }
    if (s === 1) {
      if (form.emergency_contact_name.trim().length < 2)
        return "Please enter an emergency contact name.";
      if (form.emergency_contact_phone.trim().length < 6)
        return "Please enter a valid emergency contact phone.";
    }
    if (s === 2) {
      if (form.reason_for_visit.trim().length < 3)
        return "Please describe your reason for admission / symptoms.";
    }
    if (s === 4) {
      if (form.signer_name.trim().length < 2)
        return "Please enter the name of the person signing this form.";
      if (!form.consent_accepted)
        return "Please tick the checkbox to accept the consent declaration.";
    }
    return null;
  };

  const goNext = () => {
    const err = validateStep(step);
    if (err) {
      setError(err);
      return;
    }
    setError("");
    if (step === 0 && !form.signer_name && form.full_name.length <= 160) {
      setField("signer_name", form.full_name);
    }
    setStep((prev) => Math.min(prev + 1, STEPS.length - 1));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const goPrev = () => {
    setError("");
    setStep((prev) => Math.max(prev - 1, 0));
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    if (submitting || !meta) return;

    if (step < STEPS.length - 1) {
      goNext();
      return;
    }

    for (let i = 0; i < STEPS.length; i++) {
      const validationError = validateStep(i);

      if (validationError) {
        setStep(i);
        setError(validationError);
        return;
      }
    }

    setError("");
    setSubmitting(true);

    try {
      const fd = new FormData();

      Object.entries(form).forEach(([key, value]) => {
        fd.append(key, String(value));
      });

      fd.set("consent_version", meta.consent_version);

      const response = await api.submitPublicAdmission(fd);

      setForm(INITIAL_FORM);
      setResetCountdown(45);
      setReceipt(response);
    } catch (submitErr) {
      setError(
        submitErr instanceof Error
          ? submitErr.message
          : "Submission failed. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (loadError) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <div className="card max-w-md p-6 text-center">
          <ShieldAlert className="mx-auto h-10 w-10 text-rose-500" />
          <h1 className="mt-3 text-lg font-bold text-slate-900">
            Unable to load admission form
          </h1>
          <p className="mt-1 text-sm text-slate-600">{loadError}</p>
        </div>
      </div>
    );
  }

  if (!meta) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading admission form...
      </div>
    );
  }

  if (receipt) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-50 to-slate-100 p-4">
        <div className="card w-full max-w-xl p-8 text-center">
          <CheckCircle2 className="mx-auto h-14 w-14 text-emerald-500" />
          <h1 className="mt-4 text-2xl font-bold text-slate-900">
            Admission Form Submitted
          </h1>
          <p className="mt-2 text-sm text-slate-600">{receipt.message}</p>

          <div className="mt-6 grid grid-cols-2 gap-4 rounded-xl bg-brand-50 p-5 text-left">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Reference No.
              </div>
              <div className="mt-0.5 text-lg font-extrabold text-brand-800">
                {receipt.admission_no}
              </div>
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Patient ID (UHID)
              </div>
              <div className="mt-0.5 text-lg font-extrabold text-brand-800">
                {receipt.uhid}
              </div>
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Patient Name
              </div>
              <div className="mt-0.5 text-sm font-semibold text-slate-900">
                {receipt.patient_name}
              </div>
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Status
              </div>
              <div className="mt-1">
                <StatusBadge status={receipt.status} />
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={handleStartNew}
            className="btn-primary mt-7 w-full"
          >
            <RotateCcw className="h-4 w-4" />
            Start New Patient Form
          </button>
          <p className="mt-3 text-xs text-slate-400">
            This screen will reset automatically in {resetCountdown}s for
            privacy.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 pb-14">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-lg font-bold text-white">
              +
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900 sm:text-lg">
                {meta.clinic_name}
              </h1>
              <p className="text-xs text-slate-500">
                Patient Self-Service Admission Form
              </p>
            </div>
          </div>
          <Link
            to="/"
            className="text-xs font-medium text-slate-500 hover:text-slate-800"
          >
            Home
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 pt-6">
        {/* Stepper */}
        <ol className="mb-6 grid grid-cols-5 gap-2">
          {STEPS.map((label, idx) => (
            <li key={label} className="flex flex-col items-center text-center">
              <div
                className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold transition ${
                  idx < step
                    ? "bg-emerald-600 text-white"
                    : idx === step
                      ? "bg-brand-700 text-white ring-4 ring-brand-100"
                      : "bg-slate-200 text-slate-500"
                }`}
              >
                {idx + 1}
              </div>
              <span
                className={`mt-1.5 hidden text-[11px] font-medium sm:block ${
                  idx === step ? "text-brand-800" : "text-slate-500"
                }`}
              >
                {label}
              </span>
            </li>
          ))}
        </ol>

        <form onSubmit={handleSubmit} className="card p-6 sm:p-8">
          <h2 className="text-lg font-bold text-slate-900">
            Step {step + 1}: {STEPS[step]}
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Fields marked with <span className="text-rose-500">*</span> are
            required.
          </p>

          <div className="mt-6 space-y-5">
            {step === 0 && (
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label htmlFor="full_name" className="field-label">
                    Full Name <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="full_name"
                    required
                    minLength={2}
                    maxLength={180}
                    className="field-input"
                    value={form.full_name}
                    onChange={(e) => setField("full_name", e.target.value)}
                    placeholder="e.g., Aarav Sharma"
                  />
                </div>
                <div>
                  <label htmlFor="date_of_birth" className="field-label">Date of Birth</label>
                  <input
                    id="date_of_birth"
                    type="date"
                    className="field-input"
                    value={form.date_of_birth}
                    onChange={(e) => setField("date_of_birth", e.target.value)}
                  />
                </div>
                <div>
                  <label htmlFor="age_years" className="field-label">Age (Years)</label>
                  <input
                    id="age_years"
                    type="number"
                    min={0}
                    max={130}
                    className="field-input"
                    value={form.age_years}
                    onChange={(e) => setField("age_years", e.target.value)}
                    placeholder="e.g., 34"
                  />
                </div>
                <div>
                  <label htmlFor="gender" className="field-label">
                    Gender <span className="text-rose-500">*</span>
                  </label>
                  <select
                    id="gender"
                    required
                    className="field-input"
                    value={form.gender}
                    onChange={(e) => setField("gender", e.target.value)}
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="blood_group" className="field-label">Blood Group</label>
                  <select
                    id="blood_group"
                    className="field-input"
                    value={form.blood_group}
                    onChange={(e) => setField("blood_group", e.target.value)}
                  >
                    <option value="">Unknown / Select</option>
                    {["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"].map(
                      (bg) => (
                        <option key={bg} value={bg}>
                          {bg}
                        </option>
                      ),
                    )}
                  </select>
                </div>
                <div>
                  <label htmlFor="phone" className="field-label">
                    Phone Number <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="phone"
                    required
                    minLength={6}
                    maxLength={40}
                    type="tel"
                    className="field-input"
                    value={form.phone}
                    onChange={(e) => setField("phone", e.target.value)}
                    placeholder="+91 98765 43210"
                  />
                </div>
                <div>
                  <label htmlFor="email" className="field-label">Email Address</label>
                  <input
                    id="email"
                    maxLength={140}
                    type="email"
                    className="field-input"
                    value={form.email}
                    onChange={(e) => setField("email", e.target.value)}
                    placeholder="name@example.com"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label htmlFor="address" className="field-label">
                    Residential Address <span className="text-rose-500">*</span>
                  </label>
                  <textarea
                    id="address"
                    required
                    minLength={5}
                    maxLength={1000}
                    rows={3}
                    className="field-input"
                    value={form.address}
                    onChange={(e) => setField("address", e.target.value)}
                    placeholder="House/Flat no., Street, City, PIN"
                  />
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label htmlFor="emergency_contact_name" className="field-label">
                    Emergency Contact Name{" "}
                    <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emergency_contact_name"
                    required
                    minLength={2}
                    maxLength={160}
                    className="field-input"
                    value={form.emergency_contact_name}
                    onChange={(e) =>
                      setField("emergency_contact_name", e.target.value)
                    }
                    placeholder="Full name of family member or attendant"
                  />
                </div>
                <div>
                  <label htmlFor="emergency_contact_relation" className="field-label">
                    Relationship <span className="text-rose-500">*</span>
                  </label>
                  <select
                    id="emergency_contact_relation"
                    required
                    className="field-input"
                    value={form.emergency_contact_relation}
                    onChange={(e) =>
                      setField("emergency_contact_relation", e.target.value)
                    }
                  >
                    {[
                      "Spouse",
                      "Parent",
                      "Child",
                      "Sibling",
                      "Friend",
                      "Guardian",
                      "Other",
                    ].map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="emergency_contact_phone" className="field-label">
                    Emergency Phone Number{" "}
                    <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emergency_contact_phone"
                    required
                    minLength={6}
                    maxLength={40}
                    type="tel"
                    className="field-input"
                    value={form.emergency_contact_phone}
                    onChange={(e) =>
                      setField("emergency_contact_phone", e.target.value)
                    }
                    placeholder="+91 98765 00001"
                  />
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-4">
                <div>
                  <label htmlFor="reason_for_visit" className="field-label">
                    Reason for Admission / Symptoms{" "}
                    <span className="text-rose-500">*</span>
                  </label>
                  <textarea
                    id="reason_for_visit"
                    required
                    minLength={3}
                    maxLength={2000}
                    rows={3}
                    className="field-input"
                    value={form.reason_for_visit}
                    onChange={(e) =>
                      setField("reason_for_visit", e.target.value)
                    }
                    placeholder="Describe your main symptoms, complaint, or planned procedure..."
                  />
                </div>
                <div>
                  <label htmlFor="allergies" className="field-label">
                    Known Allergies (medications, food, etc.)
                  </label>
                  <input
                    id="allergies"
                    maxLength={2000}
                    className="field-input"
                    value={form.allergies}
                    onChange={(e) => setField("allergies", e.target.value)}
                    placeholder="Leave blank if none"
                  />
                </div>
                <div>
                  <label htmlFor="medical_history" className="field-label">
                    Past Medical / Surgical History
                  </label>
                  <textarea
                    id="medical_history"
                    maxLength={4000}
                    rows={2}
                    className="field-input"
                    value={form.medical_history}
                    onChange={(e) =>
                      setField("medical_history", e.target.value)
                    }
                    placeholder="e.g., Diabetes, Hypertension, Asthma, prior surgeries..."
                  />
                </div>
                <div>
                  <label htmlFor="current_medications" className="field-label">Current Medications</label>
                  <textarea
                    id="current_medications"
                    maxLength={4000}
                    rows={2}
                    className="field-input"
                    value={form.current_medications}
                    onChange={(e) =>
                      setField("current_medications", e.target.value)
                    }
                    placeholder="List any medicines currently being taken"
                  />
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-6">
                <fieldset>
                  <legend className="field-label">
                    Preferred Doctor (Optional)
                  </legend>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {meta.doctors.map((d) => {
                      const selected =
                        form.preferred_doctor_id === String(d.id);
                      return (
                        <button
                          key={d.id}
                          type="button"
                          aria-pressed={selected}
                          onClick={() =>
                            setField(
                              "preferred_doctor_id",
                              selected ? "" : String(d.id),
                            )
                          }
                          className={`rounded-xl border p-4 text-left transition ${
                            selected
                              ? "border-brand-700 bg-brand-50 ring-2 ring-brand-600/20"
                              : "border-slate-200 bg-white hover:border-slate-300"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <div className="font-semibold text-slate-900">
                                {d.full_name}
                              </div>
                              <div className="text-xs text-slate-500">
                                {d.specialization} · {d.department_name}
                              </div>
                            </div>
                            <StatusBadge status={d.status} />
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </fieldset>

                <fieldset>
                  <legend className="field-label">
                    Preferred Room / Ward Type (Optional)
                  </legend>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {meta.wards.map((w) => {
                      const selected = form.preferred_ward_id === String(w.id);
                      return (
                        <button
                          key={w.id}
                          type="button"
                          aria-pressed={selected}
                          onClick={() =>
                            setField(
                              "preferred_ward_id",
                              selected ? "" : String(w.id),
                            )
                          }
                          className={`rounded-xl border p-4 text-left transition ${
                            selected
                              ? "border-brand-700 bg-brand-50 ring-2 ring-brand-600/20"
                              : "border-slate-200 bg-white hover:border-slate-300"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <div className="font-semibold text-slate-900">
                                {w.name}
                              </div>
                              <div className="text-xs text-slate-500">
                                {w.floor}
                              </div>
                            </div>
                            <span
                              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                                w.available_beds > 0
                                  ? "bg-emerald-50 text-emerald-700"
                                  : "bg-slate-100 text-slate-500"
                              }`}
                            >
                              {w.available_beds} free
                            </span>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                  <p className="mt-2 text-xs text-slate-500">
                    Final doctor and bed assignment will be confirmed by
                    reception staff.
                  </p>
                </fieldset>
              </div>
            )}

            {step === 4 && (
              <div className="space-y-5">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
                  <div className="mb-1 font-bold text-slate-900">
                    Consent &amp; Declaration ({meta.consent_version})
                  </div>
                  {meta.consent_text}
                </div>

                <label htmlFor="consent_accepted" className="flex items-start gap-3 rounded-lg border border-slate-200 p-3.5 text-sm text-slate-800">
                  <input
                    id="consent_accepted"
                    required
                    type="checkbox"
                    checked={form.consent_accepted}
                    onChange={(e) =>
                      setField("consent_accepted", e.target.checked)
                    }
                    className="mt-0.5 h-4.5 w-4.5 accent-brand-700"
                  />
                  <span>
                    I have read and agree to the consent &amp; declaration
                    above.
                  </span>
                </label>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label htmlFor="signer_name" className="field-label">
                      Consent Given By (Full Name){" "}
                      <span className="text-rose-500">*</span>
                    </label>
                    <input
                      id="signer_name"
                      required
                      minLength={2}
                      maxLength={160}
                      className="field-input"
                      value={form.signer_name}
                      onChange={(e) => setField("signer_name", e.target.value)}
                      placeholder="Patient or Guardian name"
                    />
                  </div>
                  <div>
                    <label htmlFor="signer_relation" className="field-label">
                      Relationship to Patient
                    </label>
                    <select
                      id="signer_relation"
                      className="field-input"
                      value={form.signer_relation}
                      onChange={(e) =>
                        setField("signer_relation", e.target.value)
                      }
                    >
                      {[
                        "Self",
                        "Spouse",
                        "Parent",
                        "Child",
                        "Guardian",
                        "Other",
                      ].map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            )}
          </div>

          {error && (
            <div className="mt-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {error}
            </div>
          )}

          <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-5">
            <button
              type="button"
              onClick={goPrev}
              disabled={step === 0 || submitting}
              className="btn-secondary"
            >
              <ChevronLeft className="h-4 w-4" /> Back
            </button>

            {step < STEPS.length - 1 ? (
              <button type="button" onClick={goNext} className="btn-primary">
                Next <ChevronRight className="h-4 w-4" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={submitting}
                className="btn-primary"
              >
                {submitting ? "Submitting..." : "Submit Admission Form"}
              </button>
            )}
          </div>
        </form>
      </main>
    </div>
  );
}
