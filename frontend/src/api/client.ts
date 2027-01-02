import type {
  AdmissionDetail,
  AdmissionSummary,
  ApproveAdmissionRequest,
  AuthStatus,
  Bed,
  BedCreate,
  DashboardSummary,
  Department,
  Doctor,
  DoctorCreate,
  DoctorUpdate,
  DoctorStatus,
  MovementAction,
  Ward,
  WardCreate,
  PublicAdmissionReceipt,
  PublicMetadata,
} from "../types";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);

    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);

  if (
    init.body &&
    !(init.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(path, {
    ...init,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;

    try {
      const data = await response.json();

      if (typeof data?.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data?.detail) && data.detail.length > 0) {
        message =
          data.detail
            .map((item: { msg?: string }) => item.msg)
            .filter(Boolean)
            .join("; ") || message;
      }
    } catch {
      // Preserve the default error message
      // if the response body is not JSON.
    }

    throw new ApiError(message, response.status);
  }

  return response.json() as Promise<T>;
}

export const api = {
  login: (password: string) =>
    request<AuthStatus>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),

  logout: () =>
    request<{ ok: boolean }>("/api/auth/logout", {
      method: "POST",
    }),

  me: () => request<AuthStatus>("/api/auth/me"),

  changePassword: (current_password: string, new_password: string) =>
    request<{ ok: boolean; message: string }>("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({
        current_password,
        new_password,
      }),
    }),

  getDepartments: () => request<Department[]>("/api/departments"),

  createDepartment: (name: string) =>
    request<Department>("/api/departments", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),

  getDoctors: (includeInactive = false) =>
    request<Doctor[]>(
      `/api/doctors${includeInactive ? "?include_inactive=true" : ""}`,
    ),

  createDoctor: (payload: DoctorCreate) =>
    request<Doctor>("/api/doctors", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateDoctor: (id: number, payload: DoctorUpdate) =>
    request<Doctor>(`/api/doctors/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  updateDoctorStatus: (id: number, status: DoctorStatus) =>
    request<Doctor>(`/api/doctors/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  // Wards & Beds

  getWards: () => request<Ward[]>("/api/wards"),

  createWard: (payload: WardCreate) =>
    request<Ward>("/api/wards", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getBeds: (onlyAvailable = false) =>
    request<Bed[]>(`/api/beds${onlyAvailable ? "?only_available=true" : ""}`),

  createBed: (payload: BedCreate) =>
    request<Bed>("/api/beds", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Public patient admission

  getPublicMetadata: () => request<PublicMetadata>("/api/public/metadata"),

  submitPublicAdmission: (formData: FormData) =>
    request<PublicAdmissionReceipt>("/api/public/admissions", {
      method: "POST",
      body: formData,
    }),

  // Staff admission management

  getAdmissions: (status = "All", q = "") => {
    const params = new URLSearchParams();

    if (status && status !== "All") {
      params.set("status", status);
    }

    if (q.trim()) {
      params.set("q", q.trim());
    }

    const queryString = params.toString();

    return request<AdmissionSummary[]>(
      `/api/admissions${queryString ? `?${queryString}` : ""}`,
    );
  },

  getAdmission: (id: number) =>
    request<AdmissionDetail>(`/api/admissions/${id}`),

  approveAdmission: (id: number, payload: ApproveAdmissionRequest) =>
    request<AdmissionDetail>(`/api/admissions/${id}/approve`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  rejectAdmission: (id: number, reason: string) =>
    request<AdmissionDetail>(`/api/admissions/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  // Patient movement management

  addMovement: (id: number, event_type: MovementAction, notes: string) =>
    request<AdmissionDetail>(`/api/admissions/${id}/movements`, {
      method: "POST",
      body: JSON.stringify({
        event_type,
        notes,
      }),
    }),
  // Dashboard

  getDashboard: () => request<DashboardSummary>("/api/dashboard/summary"),
};

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";

  // Backend timestamps are stored in UTC.
  const hasTimezone = /(?:Z|[+-]\d{2}:\d{2})$/i.test(iso);

  const date = new Date(hasTimezone ? iso : `${iso}Z`);

  if (Number.isNaN(date.getTime())) {
    return iso;
  }

  return date.toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
