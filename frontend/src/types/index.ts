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
