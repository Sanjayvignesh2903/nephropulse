import { useMutation, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import { queryKeys } from '../../api/queries'
import type { DecisionBody, HilAction, PatientDetail, WorklistItem } from '../../api/types'
import { useOnline } from '../../context/ConnectivityContext'
import { useNurse } from '../../context/NurseContext'
import { useToast } from '../../context/ToastContext'
import { formatDateTime } from '../../lib/format'
import { PriorityBadge, StatusBadge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { InteractiveCard } from '../ui/InteractiveCard'

type Mode = DecisionBody['decision']

interface MutationContext {
  previous?: PatientDetail
  lists: Array<[QueryKey, WorklistItem[] | undefined]>
}

function verb(decision: Mode): string {
  if (decision === 'APPROVED') return 'approved'
  if (decision === 'OVERRIDDEN') return 'overridden'
  return 'rejected'
}

export function DecisionCard({
  action,
  showPatientLink = false,
  index = 0,
}: {
  action: HilAction
  showPatientLink?: boolean
  index?: number
}) {
  const online = useOnline()
  const { nurseId } = useNurse()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const [mode, setMode] = useState<'OVERRIDDEN' | 'REJECTED' | null>(null)
  const [activeDrawerMode, setActiveDrawerMode] = useState<'OVERRIDDEN' | 'REJECTED'>('OVERRIDDEN')
  const [text, setText] = useState('')

  const mutation = useMutation({
    mutationFn: (body: DecisionBody) => api.decide(action.action_id, body),
    onMutate: async (body): Promise<MutationContext> => {
      await queryClient.cancelQueries({ queryKey: ['patient', action.patient_id] })
      const previous = queryClient.getQueryData<PatientDetail>(queryKeys.patient(action.patient_id))
      const reviewedAt = new Date().toISOString()
      if (previous) {
        queryClient.setQueryData<PatientDetail>(queryKeys.patient(action.patient_id), {
          ...previous,
          actions: previous.actions.map((item) =>
            item.action_id === action.action_id
              ? {
                  ...item,
                  status: body.decision,
                  nurse_id: body.nurse_id,
                  override_reason: body.override_reason ?? null,
                  nurse_notes: body.notes ?? null,
                  reviewed_at: reviewedAt,
                }
              : item,
          ),
        })
      }
      const lists = queryClient.getQueriesData<WorklistItem[]>({ queryKey: ['worklist'] })
      if (action.status === 'PENDING_REVIEW') {
        for (const [key, rows] of lists) {
          if (!rows) continue
          queryClient.setQueryData<WorklistItem[]>(
            key,
            rows.map((row) =>
              row.patient_id === action.patient_id
                ? { ...row, pending_actions_count: Math.max(0, row.pending_actions_count - 1) }
                : row,
            ),
          )
        }
      }
      return { previous, lists }
    },
    onError: (error, _body, context) => {
      if (context?.previous) {
        queryClient.setQueryData(queryKeys.patient(action.patient_id), context.previous)
      }
      for (const [key, rows] of context?.lists ?? []) {
        queryClient.setQueryData(key, rows)
      }
      const message = error instanceof ApiError ? error.message : 'Could not record the decision.'
      push(message, 'error')
    },
    onSuccess: (_result, body) => {
      push(`Action ${verb(body.decision)} by ${body.nurse_id}`, 'success')
      setMode(null)
      setText('')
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
    if (nurseId.trim().length < 2) {
      push('Set a nurse ID of at least 2 characters before deciding.', 'error')
      return
    }
    setMode(null)
    mutation.mutate({ decision: 'APPROVED', nurse_id: nurseId })
  }

  const openJustification = (nextMode: 'OVERRIDDEN' | 'REJECTED') => {
    setActiveDrawerMode(nextMode)
    setMode((curr) => (curr === nextMode ? null : nextMode))
  }

  const trimmed = text.trim()
  const confirmDisabled = !online || mutation.isPending || trimmed.length === 0

  const submitJustification = () => {
    if (!mode) return
    if (nurseId.trim().length < 2) {
      push('Set a nurse ID of at least 2 characters before deciding.', 'error')
      return
    }
    if (trimmed.length === 0) return
    mutation.mutate({
      decision: mode,
      nurse_id: nurseId,
      override_reason: trimmed.slice(0, 128),
      notes: trimmed.slice(0, 1000),
    })
  }

  return (
    <InteractiveCard
      variant="elevated"
      style={{ animationDelay: `${Math.min(index, 8) * 40}ms` }}
      className="np-cascade-item p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <PriorityBadge priority={action.priority} />
          <StatusBadge status={action.status} />
          <span className="rounded-full border border-well-line bg-well px-2.5 py-0.5 font-mono text-xs text-navy-brand">
            {action.kdigo_citation}
          </span>
        </div>
        <span className="font-mono text-xs text-slate">{action.action_id}</span>
      </div>

      <h3 className="mt-3 text-[16px] font-semibold text-navy-ink">{action.action_title}</h3>
      <p className="mt-1.5 text-sm leading-relaxed text-body">{action.rationale}</p>

      {showPatientLink ? (
        <Link
          className="mt-2.5 inline-block text-sm font-medium text-steel-blue hover:text-navy-brand hover:underline"
          to={`/workbench/${action.patient_id}`}
        >
          Open {action.patient_id} in Workbench →
        </Link>
      ) : null}

      {action.status !== 'PENDING_REVIEW' ? (
        <div className="mt-4 rounded-card border border-well-line bg-well px-4 py-3 text-xs text-body">
          <p className="font-medium text-navy-ink">
            {action.nurse_id ? <span className="font-mono text-navy-brand">{action.nurse_id}</span> : 'A nurse'}{' '}
            {action.reviewed_at ? `on ${formatDateTime(action.reviewed_at)}` : 'reviewed this action'}
          </p>
          {action.override_reason ? <p className="mt-1 text-slate">Reason: {action.override_reason}</p> : null}
          {action.nurse_notes ? <p className="mt-0.5 text-slate">Notes: {action.nurse_notes}</p> : null}
        </div>
      ) : (
        <div className="mt-4">
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              loading={mutation.isPending && !mode}
              disabled={!online}
              onClick={approveDirect}
              className="h-9 px-4 text-xs sm:text-sm"
            >
              Approve
            </Button>
            <Button
              variant="outline"
              disabled={!online || mutation.isPending}
              onClick={() => openJustification('OVERRIDDEN')}
              className="h-9 px-4 text-xs sm:text-sm"
            >
              Override
            </Button>
            <Button
              variant="dangerOutline"
              disabled={!online || mutation.isPending}
              onClick={() => openJustification('REJECTED')}
              className="h-9 px-4 text-xs sm:text-sm"
            >
              Reject
            </Button>
          </div>

          <div className="np-accordion" data-open={Boolean(mode)}>
            <div className="np-accordion-inner">
              <div className="mt-4 border-t border-well-line pt-3.5">
                <label className="block text-xs font-semibold text-navy-ink" htmlFor={`notes-${action.action_id}`}>
                  {activeDrawerMode === 'OVERRIDDEN'
                    ? 'Override reason & clinical justification (required)'
                    : 'Rejection reason & clinical justification (required)'}
                </label>
                <textarea
                  id={`notes-${action.action_id}`}
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                  rows={2}
                  maxLength={1000}
                  required
                  disabled={!mode}
                  className="mt-1.5 w-full rounded-card border border-line bg-well px-3 py-2 text-sm text-navy-ink"
                  placeholder="Enter clinical rationale before saving..."
                />
                {trimmed.length === 0 ? (
                  <p className="mt-1 text-xs font-medium text-crimson">
                    Required before saving an override or rejection.
                  </p>
                ) : null}
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button
                    variant={activeDrawerMode === 'REJECTED' ? 'dangerOutline' : 'primary'}
                    loading={mutation.isPending && Boolean(mode)}
                    disabled={confirmDisabled}
                    onClick={submitJustification}
                    className="h-9 px-4 text-xs"
                  >
                    Confirm {verb(activeDrawerMode)}
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setMode(null)
                      setText('')
                    }}
                    className="h-9 px-3 text-xs"
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </InteractiveCard>
  )
}
