import { PATIENT_FETCH_CONCURRENCY, WORKLIST_FETCH_LIMIT } from '../constants'
import type {
  ActionQueueResponse,
  ActivityLogEntry,
  AuditEntry,
  DecisionBody,
  DecisionResponse,
  HealthResponse,
  LabIngestBody,
  MetricsSummary,
  NewPatientBody,
  PatientDetail,
  WorklistItem,
} from './types'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function formatDetail(detail: unknown): string {
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      if (!isRecord(item)) return String(item)
      const msg = typeof item.msg === 'string' ? item.msg : 'Invalid value'
      const loc = Array.isArray(item.loc)
        ? item.loc.filter((part) => part !== 'body').map(String).join('.')
        : ''
      return loc ? `${loc}: ${msg}` : msg
    })
    return parts.filter(Boolean).join(' ') || 'Request failed'
  }
  return 'Request failed'
}

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '')

export function buildApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return `${API_BASE_URL}${normalizedPath}`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  let token: string | null = null
  try {
    token = window.localStorage.getItem('nephropulse_auth_token')
  } catch {
    token = null
  }
  try {
    response = await fetch(buildApiUrl(path), {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
    })
  } catch {
    throw new ApiError(0, 'Backend unreachable.')
  }

  if (response.status === 204) return undefined as T

  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text) as unknown
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    const detail = isRecord(payload) ? payload.detail : undefined
    throw new ApiError(response.status, formatDetail(detail) || response.statusText || 'Request failed')
  }

  return payload as T
}

function createLimiter(max: number) {
  let active = 0
  const queue: Array<() => void> = []
  const pump = () => {
    if (active >= max) return
    const job = queue.shift()
    if (!job) return
    active += 1
    job()
  }
  return function limit<T>(task: () => Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      queue.push(() => {
        task().then(resolve, reject).finally(() => {
          active -= 1
          pump()
        })
      })
      pump()
    })
  }
}

const limitPatientFetch = createLimiter(PATIENT_FETCH_CONCURRENCY)

export interface WorklistQuery {
  rapidOnly?: boolean
  riskTier?: string
  limit?: number
}

export const api = {
  health(): Promise<HealthResponse> {
    return request<HealthResponse>('/health')
  },

  metrics(): Promise<MetricsSummary> {
    return request<MetricsSummary>('/api/v1/metrics/summary')
  },

  worklist(query: WorklistQuery = {}): Promise<WorklistItem[]> {
    const params = new URLSearchParams()
    params.set('rapid_only', query.rapidOnly ? 'true' : 'false')
    params.set('limit', String(query.limit ?? WORKLIST_FETCH_LIMIT))
    if (query.riskTier) params.set('risk_tier', query.riskTier)
    return request<WorklistItem[]>(`/api/v1/worklist?${params.toString()}`)
  },

  patient(patientId: string): Promise<PatientDetail> {
    return limitPatientFetch(() =>
      request<PatientDetail>(`/api/v1/patients/${encodeURIComponent(patientId)}`),
    )
  },

  createPatient(body: NewPatientBody): Promise<WorklistItem> {
    return request<WorklistItem>('/api/v1/patients', {
      method: 'POST',
      body: JSON.stringify(body),
    })
  },

  ingestLab(body: LabIngestBody): Promise<WorklistItem> {
    return request<WorklistItem>('/api/v1/ingest/lab', {
      method: 'POST',
      body: JSON.stringify(body),
    })
  },

  decide(actionId: string, body: DecisionBody): Promise<DecisionResponse> {
    return request<DecisionResponse>(`/api/v1/actions/${encodeURIComponent(actionId)}/decision`, {
      method: 'POST',
      body: JSON.stringify(body),
    })
  },

  audit(patientId?: string, limit = 100): Promise<AuditEntry[]> {
    const params = new URLSearchParams()
    params.set('limit', String(limit))
    if (patientId) params.set('patient_id', patientId)
    return request<AuditEntry[]>(`/api/v1/audit?${params.toString()}`)
  },

  actionQueue(): Promise<ActionQueueResponse> {
    return request<ActionQueueResponse>('/api/v1/actions/queue')
  },

  activityLogs(patientId?: string, limit = 200): Promise<ActivityLogEntry[]> {
    const params = new URLSearchParams()
    params.set('limit', String(limit))
    if (patientId) params.set('patient_id', patientId)
    return request<ActivityLogEntry[]>(`/api/v1/audit/activity?${params.toString()}`)
  },
}
