export interface AuthStatus {
  authenticated: boolean;
  role: string;
  clinic_name: string;
}

export const DAY_LABELS = [
  "Mon",
  "Tue",
  "Wed",
  "Thu",
  "Fri",
  "Sat",
  "Sun",
] as const;

export type DoctorStatus = "Available" | "In Consultation" | "On Leave";

export interface Department {
  id: number;
  name: string;
  is_active: boolean;
}

export interface DoctorSchedule {
  id?: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
  notes: string;
}

export interface Doctor {
  id: number;
  full_name: string;
  specialization: string;
  qualification: string;
  registration_no: string;
  phone: string;
  consultation_fee: string | number | null;
  department_id: number;
  department_name: string;
  status: DoctorStatus;
  is_active: boolean;
  schedules: DoctorSchedule[];
}

export interface DoctorCreate {
  full_name: string;
  specialization: string;
  qualification: string;
  registration_no: string;
  phone: string;
  consultation_fee: number | null;
  department_id: number;
  status: DoctorStatus;
  is_active?: boolean;
  schedules: DoctorSchedule[];
}

export type DoctorUpdate = Partial<DoctorCreate>;

export interface PublicDoctor {
  id: number;
  full_name: string;
  specialization: string;
  qualification: string;
  department_id: number;
  department_name: string;
  status: DoctorStatus;
  consultation_fee: string | number | null;
  schedules: DoctorSchedule[];
}

export interface PublicWard {
  id: number;
  name: string;
  ward_type: string;
  floor: string;
  daily_rate: string | number | null;
  available_beds: number;
}

export interface PublicMetadata {
  clinic_name: string;
  clinic_address: string;
  clinic_phone: string;
  clinic_email: string;
  consent_text: string;
  consent_version: string;
  doctors: PublicDoctor[];
  wards: PublicWard[];
}

export interface PublicAdmissionReceipt {
  admission_no: string;
  uhid: string;
  patient_name: string;
  status: string;
  submitted_at: string;
  message: string;
}

export type BedStatus = "Available" | "Occupied";

export interface Bed {
  id: number;
  ward_id: number;
  ward_name: string;
  room_no: string;
  bed_label: string;
  status: BedStatus;
  is_active: boolean;
  current_admission_id: number | null;
  current_patient_name: string | null;
}

export interface Ward {
  id: number;
  name: string;
  ward_type: string;
  floor: string;
  daily_rate: string | number | null;
  is_active: boolean;
  beds: Bed[];
}

export interface WardCreate {
  name: string;
  ward_type: string;
  floor: string;
  daily_rate: number | null;
}

export interface BedCreate {
  ward_id: number;
  room_no: string;
  bed_label: string;
}

export type AdmissionStatus =
  | "Pending"
  | "Admitted"
  | "Discharged"
  | "Rejected"
  | "Cancelled";

export interface Patient {
  id: number;
  uhid: string;
  full_name: string;
  date_of_birth: string | null;
  age_years: number | null;
  gender: string;
  blood_group: string;
  phone: string;
  email: string;
  address: string;
  emergency_contact_name: string;
  emergency_contact_relation: string;
  emergency_contact_phone: string;
}

export type PatientPresence = "In Ward" | "Temporarily Out";

export type MovementAction = "Temp Out" | "Returned";

export interface CreateMovementRequest {
  event_type: MovementAction;
  notes: string;
}

export interface Movement {
  id: number;
  admission_id: number;
  event_type: string;
  event_time: string;
  from_bed_label: string | null;
  to_bed_label: string | null;
  notes: string;
}

export interface AdmissionSummary {
  id: number;
  admission_no: string;
  uhid: string;
  patient_name: string;
  patient_phone: string;
  status: AdmissionStatus;

  attending_doctor_name: string | null;
  preferred_doctor_name: string | null;

  bed_label: string | null;
  ward_name: string | null;
  preferred_ward_name: string | null;

  reason_for_visit: string;

  submitted_at: string;
  admitted_at: string | null;
  discharged_at: string | null;
}

export interface AdmissionDetail {
  id: number;
  admission_no: string;
  status: AdmissionStatus;
  presence_status: PatientPresence | null;

  patient: Patient;

  preferred_doctor_id: number | null;
  preferred_doctor_name: string | null;

  attending_doctor_id: number | null;
  attending_doctor_name: string | null;

  preferred_ward_id: number | null;
  preferred_ward_name: string | null;

  bed_id: number | null;
  bed_label: string | null;
  room_no: string | null;
  ward_name: string | null;

  reason_for_visit: string;
  allergies: string;
  medical_history: string;
  current_medications: string;

  signer_name: string;
  signer_relation: string;
  consent_version: string;
  consent_accepted_at: string;

  submitted_at: string;
  admitted_at: string | null;
  discharged_at: string | null;

  staff_notes: string;

  movements: Movement[];
}

export interface ApproveAdmissionRequest {
  attending_doctor_id: number;
  bed_id: number;
  staff_notes: string;
}

export interface DashboardPendingAdmission {
  id: number;
  admission_no: string;
  patient_name: string;
  submitted_at: string;
}

export interface DashboardDoctor {
  id: number;
  full_name: string;
  specialization: string;
  department_name: string;
  status: DoctorStatus;
}

export interface DashboardMovement {
  id: number;
  admission_id: number;
  admission_no: string;
  patient_name: string;
  event_type: string;
  event_time: string;
}

export interface DashboardSummary {
  patients_total: number;

  doctors_available: number;
  doctors_total: number;

  beds_available: number;
  beds_occupied: number;
  beds_total: number;
  bed_occupancy_pct: number;

  pending_admissions: number;
  currently_admitted: number;
  temporarily_out: number;

  today_checkins: number;

  pending_preview: DashboardPendingAdmission[];

  available_doctors: DashboardDoctor[];

  recent_movements: DashboardMovement[];
}
