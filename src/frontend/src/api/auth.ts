import { ApiError, buildApiUrl } from './client'

export interface ClinicianProfile {
  clinician_id: string
  full_name: string
  email: string
  mobile_number: string
  role: 'Nurse' | 'Doctor' | (string & {})
  is_verified: boolean
}

export interface AuthTokenResponse {
  access_token: string
  token_type: string
  clinician: ClinicianProfile
}

export interface OtpDispatchResponse {
  message: string
  email: string
  demo_mode: boolean
  demo_otp_preview: string | null
}

export interface PatientNote {
  id: number
  patient_id: string
  note_text: string
  entered_by_id: string
  entered_by_name: string
  entered_by_role: string
  created_at: string
}

export const AUTH_TOKEN_KEY = 'nephropulse_auth_token'

export function readStoredToken(): string | null {
  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY)
  } catch {
    return null
  }
}

async function authFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const token = readStoredToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
  const response = await fetch(buildApiUrl(url), { ...init, headers })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const data = (await response.json()) as { detail?: unknown }
      if (typeof data.detail === 'string') message = data.detail
      else if (Array.isArray(data.detail) && data.detail.length > 0) {
        const first = data.detail[0] as { msg?: string }
        if (first?.msg) message = first.msg
      }
    } catch {
      // keep fallback message
    }
    throw new ApiError(response.status, message)
  }
  return (await response.json()) as T
}

export const authApi = {
  login: (identifier: string, password: string) =>
    authFetch<AuthTokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password }),
    }),
  register: (body: {
    full_name: string
    role: 'Nurse' | 'Doctor'
    clinician_id: string
    email: string
    mobile_number: string
    password: string
  }) =>
    authFetch<OtpDispatchResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  verifyOtp: (email: string, otp_code: string) =>
    authFetch<AuthTokenResponse>('/api/v1/auth/verify-otp', {
      method: 'POST',
      body: JSON.stringify({ email, otp_code }),
    }),
  resendOtp: (email: string, purpose: 'signup' | 'reset') =>
    authFetch<OtpDispatchResponse>('/api/v1/auth/resend-otp', {
      method: 'POST',
      body: JSON.stringify({ email, purpose }),
    }),
  me: () => authFetch<ClinicianProfile>('/api/v1/auth/me'),
  forgotPassword: (clinician_id: string, mobile_number: string) =>
    authFetch<OtpDispatchResponse>('/api/v1/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ clinician_id, mobile_number }),
    }),
  resetPassword: (clinician_id: string, otp_code: string, new_password: string) =>
    authFetch<{ message: string }>('/api/v1/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ clinician_id, otp_code, new_password }),
    }),
  listNotes: (patientId: string) => authFetch<PatientNote[]>(`/api/v1/patients/${encodeURIComponent(patientId)}/notes`),
  addNote: (patientId: string, note_text: string) =>
    authFetch<PatientNote>(`/api/v1/patients/${encodeURIComponent(patientId)}/notes`, {
      method: 'POST',
      body: JSON.stringify({ note_text }),
    }),
}
