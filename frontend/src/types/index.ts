export interface AuthStatus {
  authenticated: boolean;
  role: string;
  clinic_name: string;
}


export const DAY_LABELS = [
  'Mon',
  'Tue',
  'Wed',
  'Thu',
  'Fri',
  'Sat',
  'Sun',
] as const;


export type DoctorStatus =
  | 'Available'
  | 'In Consultation'
  | 'On Leave';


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