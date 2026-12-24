import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { WORKLIST_FETCH_LIMIT } from '../constants'
import { api } from './client'

export const queryKeys = {
  health: ['health'] as const,
  metrics: ['metrics'] as const,
  worklist: (rapidOnly: boolean) => ['worklist', { rapidOnly, limit: WORKLIST_FETCH_LIMIT }] as const,
  patient: (patientId: string) => ['patient', patientId] as const,
  audit: (patientId: string, limit: number) => ['audit', { patientId, limit }] as const,
  actionQueue: ['actionQueue'] as const,
  activityLogs: (patientId: string, limit: number) => ['activityLogs', { patientId, limit }] as const,
}

export function useHealthQuery() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: () => api.health(),
    refetchInterval: 15_000,
    retry: false,
    staleTime: 0,
  })
}

export function useMetricsQuery() {
  return useQuery({
    queryKey: queryKeys.metrics,
    queryFn: () => api.metrics(),
  })
}

export function useWorklistQuery(rapidOnly: boolean) {
  return useQuery({
    queryKey: queryKeys.worklist(rapidOnly),
    queryFn: () => api.worklist({ rapidOnly, limit: WORKLIST_FETCH_LIMIT }),
    placeholderData: keepPreviousData,
  })
}

export function usePatientQuery(patientId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.patient(patientId ?? ''),
    queryFn: () => api.patient(patientId ?? ''),
    enabled: Boolean(patientId),
    staleTime: 60_000,
  })
}

export function useAuditQuery(patientId: string, limit: number) {
  return useQuery({
    queryKey: queryKeys.audit(patientId, limit),
    queryFn: () => api.audit(patientId || undefined, limit),
  })
}

export function useActionQueueQuery() {
  return useQuery({
    queryKey: queryKeys.actionQueue,
    queryFn: () => api.actionQueue(),
  })
}

export function useActivityLogsQuery(patientId = '', limit = 200) {
  return useQuery({
    queryKey: queryKeys.activityLogs(patientId, limit),
    queryFn: () => api.activityLogs(patientId || undefined, limit),
  })
}
