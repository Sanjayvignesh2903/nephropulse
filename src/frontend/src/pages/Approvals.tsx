import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowUpRight, ClipboardCheck, FileDown, History, RefreshCw, ShieldCheck } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api/client'
import { useActionQueueQuery, useActivityLogsQuery } from '../api/queries'
import type { ActionQueueItem, DecisionBody } from '../api/types'
import { PriorityBadge, StatusBadge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'
import { InteractiveCard } from '../components/ui/InteractiveCard'
import { SectionHeading } from '../components/ui/SectionHeading'
import { Skeleton } from '../components/ui/Skeleton'
import { cn } from '../components/ui/cn'
import { useAuth } from '../context/AuthContext'
import { useOnline } from '../context/ConnectivityContext'
import { useToast } from '../context/ToastContext'
import { formatDateTime } from '../lib/format'
import { generateActivityLogsPdf } from '../lib/pdfReport'

type ReviewTab = 'pending' | 'approved' | 'rejected' | 'logs'

function RoleSignOffBadge({ roleSignoff }: { roleSignoff: string | null }) {
  if (!roleSignoff) return null
  const isDoctor = roleSignoff.toLowerCase().includes('doctor')
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold text-white',
        isDoctor ? 'bg-navy-brand' : 'bg-steel-blue',
      )}
    >
      {roleSignoff}
    </span>
  )
}

function QueueActionRow({ item }: { item: ActionQueueItem }) {
  const online = useOnline()
  const { user } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [drawerMode, setDrawerMode] = useState<'OVERRIDDEN' | 'REJECTED' | null>(null)
  const [reasonText, setReasonText] = useState('')

  const actorStamp = user ? `${user.clinician_id} · ${user.full_name} (${user.role})` : 'RN-104'

  const mutation = useMutation({
    mutationFn: (body: DecisionBody) => api.decide(item.action_id, body),
    onSuccess: (_res, body) => {
      push(`Action marked ${body.decision} by ${actorStamp}`, 'success')
      setDrawerMode(null)
      setReasonText('')
    },
    onError: (err) => {
      push(err instanceof ApiError ? err.message : 'Could not record decision.', 'error')
    },
    onSettled: async () => {
      await queryClient.invalidateQueries({ queryKey: ['actionQueue'] })
      await queryClient.invalidateQueries({ queryKey: ['activityLogs'] })
      await queryClient.invalidateQueries({ queryKey: ['patient'] })
      await queryClient.invalidateQueries({ queryKey: ['worklist'] })
      await queryClient.invalidateQueries({ queryKey: ['metrics'] })
      await queryClient.invalidateQueries({ queryKey: ['audit'] })
    },
  })

  const approveDirect = () => {
    setDrawerMode(null)
    mutation.mutate({ decision: 'APPROVED', nurse_id: actorStamp })
  }

  const submitReason = () => {
    if (!drawerMode || !reasonText.trim()) return
    mutation.mutate({
      decision: drawerMode,
      nurse_id: actorStamp,
      override_reason: reasonText.trim().slice(0, 128),
      notes: reasonText.trim().slice(0, 1000),
    })
  }

  return (
    <InteractiveCard variant="elevated" className="p-5">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-bold text-navy-ink">{item.patient_name}</span>
            <span className="font-mono text-xs text-slate">{item.patient_id}</span>
            <span className="rounded-full border border-line bg-well px-2 py-0.5 font-mono text-xs text-navy-brand">
              {item.kdigo_g_stage}/{item.kdigo_a_stage}
            </span>
            <PriorityBadge priority={item.priority} />
            <StatusBadge status={item.status} />
            <RoleSignOffBadge roleSignoff={item.role_signoff} />
          </div>

          <h3 className="mt-2 text-[15px] font-semibold text-navy-ink">{item.action_title}</h3>
          <p className="mt-1 text-xs leading-relaxed text-body">
            <span className="font-mono font-semibold text-navy-brand">{item.kdigo_citation}</span>
            {' · '}
            <span className={item.egfr_slope < -5 ? 'font-mono font-semibold text-crimson' : 'font-mono text-slate'}>
              eGFR {item.egfr_slope > 0 ? '+' : ''}
              {item.egfr_slope.toFixed(1)} mL/min/yr
            </span>
            {' · '}
            {item.rationale}
          </p>

          {item.status !== 'PENDING_REVIEW' ? (
            <div className="mt-3 rounded-xl border border-line bg-well px-3.5 py-2 text-xs text-body">
              <span className="font-semibold text-navy-ink">{item.nurse_id || 'Clinician'}</span>
              {item.reviewed_at ? <span className="ml-2 font-mono text-slate">{formatDateTime(item.reviewed_at)}</span> : null}
              {item.override_reason ? <p className="mt-1 text-slate">Reason: {item.override_reason}</p> : null}
              {item.nurse_notes ? <p className="mt-0.5 text-slate">Notes: {item.nurse_notes}</p> : null}
            </div>
          ) : null}
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <Link
            to={`/patient/${item.patient_id}`}
            className="inline-flex h-9 items-center gap-1 rounded-xl border border-line bg-well px-3 text-xs font-semibold text-navy-brand transition-colors hover:border-steel-blue hover:bg-chip-bg"
          >
            Full Record
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
          </Link>

          {item.status === 'PENDING_REVIEW' ? (
            <>
              <Button
                loading={mutation.isPending && !drawerMode}
                disabled={!online}
                onClick={approveDirect}
                className="h-9 px-3.5 text-xs"
              >
                Approve
              </Button>
              <Button
                variant="outline"
                disabled={!online || mutation.isPending}
                onClick={() => setDrawerMode((m) => (m === 'OVERRIDDEN' ? null : 'OVERRIDDEN'))}
                className="h-9 px-3.5 text-xs"
              >
                Override
              </Button>
              <Button
                variant="dangerOutline"
                disabled={!online || mutation.isPending}
                onClick={() => setDrawerMode((m) => (m === 'REJECTED' ? null : 'REJECTED'))}
                className="h-9 px-3.5 text-xs"
              >
                Reject
              </Button>
            </>
          ) : null}
        </div>
      </div>

      {item.status === 'PENDING_REVIEW' ? (
        <div className="np-accordion" data-open={Boolean(drawerMode)}>
          <div className="np-accordion-inner">
            <div className="mt-3 border-t border-line pt-3">
              <label className="block text-xs font-semibold text-navy-ink">
                {drawerMode === 'OVERRIDDEN' ? 'Override Reason & Clinical Notes' : 'Rejection Reason & Clinical Notes'}
              </label>
              <textarea
                rows={2}
                value={reasonText}
                onChange={(e) => setReasonText(e.target.value)}
                placeholder="Enter reason before confirming..."
                className="mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
              />
              <div className="mt-2.5 flex gap-2">
                <Button
                  loading={mutation.isPending && Boolean(drawerMode)}
                  disabled={!online || !reasonText.trim()}
                  variant={drawerMode === 'REJECTED' ? 'dangerOutline' : 'primary'}
                  onClick={submitReason}
                  className="h-9 px-3.5 text-xs"
                >
                  Confirm {drawerMode === 'REJECTED' ? 'Reject' : 'Override'}
                </Button>
                <Button
                  variant="ghost"
                  onClick={() => {
                    setDrawerMode(null)
                    setReasonText('')
                  }}
                  className="h-9 px-3 text-xs"
                >
                  Cancel
                </Button>
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </InteractiveCard>
  )
}

export function Approvals() {
  const { user } = useAuth()
  const { push } = useToast()
  const queueQuery = useActionQueueQuery()
  const logsQuery = useActivityLogsQuery('', 200)

  const [tab, setTab] = useState<ReviewTab>('pending')
  const [urgency, setUrgency] = useState<'ALL' | 'CRITICAL' | 'MODERATE' | 'HIGH'>('ALL')
  const [search, setSearch] = useState('')

  const data = queueQuery.data
  const items = data?.items ?? []
  const logs = logsQuery.data ?? []

  const filteredActions = useMemo(() => {
    const q = search.trim().toLowerCase()
    return items.filter((item) => {
      if (tab === 'pending' && item.status !== 'PENDING_REVIEW') return false
      if (tab === 'approved' && item.status !== 'APPROVED') return false
      if (tab === 'rejected' && item.status !== 'OVERRIDDEN' && item.status !== 'REJECTED') return false
      if (urgency !== 'ALL' && item.priority !== urgency) return false
      if (
        q &&
        !item.patient_name.toLowerCase().includes(q) &&
        !item.patient_id.toLowerCase().includes(q) &&
        !item.action_title.toLowerCase().includes(q)
      ) {
        return false
      }
      return true
    })
  }, [items, tab, urgency, search])

  const filteredLogs = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return logs
    return logs.filter(
      (l) =>
        l.patient_name.toLowerCase().includes(q) ||
        l.patient_id.toLowerCase().includes(q) ||
        l.actor_name.toLowerCase().includes(q) ||
        l.event_type.toLowerCase().includes(q) ||
        l.summary.toLowerCase().includes(q),
    )
  }, [logs, search])

  const handleRefreshAll = () => {
    void queueQuery.refetch()
    void logsQuery.refetch()
  }

  const handleExportLogsPdf = () => {
    try {
      const actor = user ? `${user.full_name} (${user.role} · ${user.clinician_id})` : 'RN-104'
      generateActivityLogsPdf(filteredLogs, actor)
      push(`Exported ${filteredLogs.length} activity log entries to PDF.`, 'success')
    } catch {
      push('Could not export activity logs PDF.', 'error')
    }
  }

  const tabs: Array<{ id: ReviewTab; label: string; count: number }> = [
    { id: 'pending', label: 'Pending Review', count: data?.pending_count ?? 0 },
    { id: 'approved', label: 'Approved', count: data?.approved_count ?? 0 },
    { id: 'rejected', label: 'Overridden / Rejected', count: data?.overridden_rejected_count ?? 0 },
    { id: 'logs', label: 'Activity Logs', count: logs.length },
  ]

  const emptyActionMsg =
    tab === 'approved'
      ? 'No approved actions yet'
      : tab === 'rejected'
        ? 'No overridden or rejected actions yet'
        : 'No pending care actions'

  return (
    <div className="flex flex-col gap-6">
        <SectionHeading
          icon={ClipboardCheck}
          title="Care Review & Logs"
          subtitle="Live review queue and shared Nurse/Doctor activity log"
          right={
            <div className="flex items-center gap-2">
              <Button variant="outline" onClick={handleRefreshAll} className="h-9 px-3 text-xs">
                <RefreshCw className="h-3.5 w-3.5" aria-hidden />
                Refresh
              </Button>
              {tab === 'logs' ? (
                <Button disabled={filteredLogs.length === 0} onClick={handleExportLogsPdf} className="h-9 px-3 text-xs">
                  <FileDown className="h-3.5 w-3.5" aria-hidden />
                  Export Logs PDF
                </Button>
              ) : null}
            </div>
          }
        />

        {/* Top 4 Segmented Tabs + Search & Urgency Filter */}
        <Card variant="static" className="p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {tabs.map((t) => (
          <button
            type="button"
            onClick={() => setTab(t.id)}
            key={t.id}
            className={cn(
              'inline-flex items-center gap-1.5 rounded-control px-3 py-1.5 text-[12px] font-semibold transition-colors',
              tab === t.id
                ? 'bg-navy-brand text-white'
                : 'border border-line bg-well text-navy-ink hover:bg-chip-bg',
            )}
          >
            {t.label}
            <span
              className={cn(
                'rounded-control px-1.5 py-0.5 font-mono text-[12px] tabular-nums',
                tab === t.id ? 'bg-white/20 text-white' : 'bg-card text-slate',
              )}
            >
              {t.count}
            </span>
          </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {tab !== 'logs' ? (
                <select
                  value={urgency}
                  onChange={(e) => setUrgency(e.target.value as 'ALL' | 'CRITICAL' | 'MODERATE' | 'HIGH')}
                  aria-label="Filter by urgency"
                  className="h-9 rounded-xl px-3 text-xs"
                >
                  <option value="ALL">All Urgency</option>
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MODERATE">MODERATE</option>
                </select>
              ) : null}
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search name or ID..."
                aria-label="Search by patient name or ID"
                className="h-9 w-56 rounded-xl px-3 text-xs"
              />
            </div>
          </div>
        </Card>

        {tab === 'logs' ? (
          logsQuery.isLoading ? (
            <div className="flex flex-col gap-3">
              <Skeleton className="h-16" />
              <Skeleton className="h-16" />
              <Skeleton className="h-16" />
            </div>
          ) : logsQuery.isError ? (
            <EmptyState
              icon={History}
              title="Could not load activity logs"
              hint={logsQuery.error instanceof Error ? logsQuery.error.message : 'Unable to reach logs endpoint.'}
              action={<Button onClick={() => void logsQuery.refetch()}>Retry</Button>}
            />
          ) : filteredLogs.length === 0 ? (
            <EmptyState icon={History} title="No matching activity logs" hint="Clear your search text to view all logs." />
          ) : (
            <Card variant="static" className="overflow-hidden">
              <div className="max-h-[60vh] overflow-auto">
                <table className="w-full min-w-[780px] border-collapse text-left text-[12px]">
                  <thead className="sticky top-0 z-10 bg-well text-[12px] uppercase tracking-wide text-slate">
                    <tr className="border-b border-line">
                      <th className="px-4 py-2.5 font-semibold">Timestamp</th>
                      <th className="px-3 py-2.5 font-semibold">Event</th>
                      <th className="px-3 py-2.5 font-semibold">Patient</th>
                      <th className="px-3 py-2.5 font-semibold">Clinician</th>
                      <th className="px-4 py-2.5 font-semibold">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-well-line">
                    {filteredLogs.map((log) => (
                      <tr key={log.id} className="h-10 transition-colors hover:bg-hover-tint">
                        <td className="whitespace-nowrap px-4 py-2 font-mono text-slate">
                          {formatDateTime(log.timestamp)}
                        </td>
                        <td className="whitespace-nowrap px-3 py-2">
                          <span
                            className={cn(
                              'rounded-control px-2 py-0.5 font-semibold',
                              log.event_type.includes('Approved') || log.event_type.includes('Doctor')
                                ? 'bg-navy-brand text-white'
                                : log.event_type.includes('Rejected') || log.event_type.includes('Overridden')
                                  ? 'border border-crimson-border bg-crimson-tint text-crimson'
                                  : 'border border-line bg-well text-navy-brand',
                            )}
                          >
                            {log.event_type}
                          </span>
                        </td>
                        <td className="px-3 py-2">
                          <Link to={`/patient/${log.patient_id}`} className="hover:underline">
                            <span className="font-semibold text-navy-ink">{log.patient_name}</span>
                            <span className="ml-1.5 font-mono text-slate">{log.patient_id}</span>
                          </Link>
                        </td>
                        <td className="whitespace-nowrap px-3 py-2">
                          <span className="font-semibold text-navy-ink">{log.actor_name}</span>
                          <span className="ml-1.5 rounded-control bg-well px-1.5 py-0.5 text-[12px] font-normal text-navy-brand">
                            {log.actor_role} · {log.actor_id}
                          </span>
                        </td>
                        <td className="px-4 py-2 text-body">
                          <p>{log.summary}</p>
                          {log.reason ? <p className="mt-0.5 text-slate">Reason: {log.reason}</p> : null}
                          {log.clinical_notes && log.clinical_notes !== log.summary ? (
                            <p className="mt-0.5 text-slate">Notes: {log.clinical_notes}</p>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )
        ) : queueQuery.isLoading ? (
          <div className="flex flex-col gap-4">
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
          </div>
        ) : queueQuery.isError ? (
          <EmptyState
            icon={ShieldCheck}
            title="Could not load Care Review queue"
            hint={queueQuery.error instanceof Error ? queueQuery.error.message : 'Unable to fetch actions.'}
            action={<Button onClick={() => void queueQuery.refetch()}>Retry</Button>}
          />
        ) : filteredActions.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title={emptyActionMsg}
            hint="Switch tabs or adjust your urgency filter to inspect other records."
          />
        ) : (
          <div className="flex flex-col gap-4">
            {filteredActions.map((item) => (
              <QueueActionRow key={item.action_id} item={item} />
            ))}
          </div>
        )}
      </div>
  )
}
