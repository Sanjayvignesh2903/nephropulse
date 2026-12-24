import { useQueries } from '@tanstack/react-query'
import { Activity, ArrowRight, ClipboardCheck, Info, RefreshCw } from 'lucide-react'
import { useMemo } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { queryKeys, useMetricsQuery, usePatientQuery, useWorklistQuery } from '../api/queries'
import type { HilAction } from '../api/types'
import { TrajectoryChart } from '../components/charts/TrajectoryChart'
import { PriorityBadge, RiskBadge } from '../components/ui/Badge'
import { Button, buttonClass } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { CountUpNumber } from '../components/ui/CountUpNumber'
import { EmptyState } from '../components/ui/EmptyState'
import { ScrollReveal } from '../components/ui/ScrollReveal'
import { SectionHeading } from '../components/ui/SectionHeading'
import { Skeleton } from '../components/ui/Skeleton'
import { FLAGSHIP_PATIENT_ID } from '../constants'
import { formatEgfr, formatProb, formatSex } from '../lib/format'
import { tokens } from '../theme/tokens'

/** Compact hover popover explaining a symbol or formula. */
function HintTip({ text }: { text: string }) {
  return (
    <span className="group/tip relative inline-flex items-center align-middle" tabIndex={0} aria-label={text}>
      <Info className="h-3.5 w-3.5 text-slate transition-colors group-hover/tip:text-navy-brand" aria-hidden />
      <span
        role="tooltip"
        className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-1.5 w-48 -translate-x-1/2 rounded-control border border-line bg-navy-ink px-2.5 py-1.5 text-center text-[12px] font-normal leading-4 text-white opacity-0 shadow-card-hover transition-opacity duration-150 group-hover/tip:opacity-100 group-focus/tip:opacity-100"
      >
        {text}
      </span>
    </span>
  )
}

interface KpiBoxProps {
  label: string
  value: number
  formula: string
  tip: string
  ctaLabel: string
  onAction: () => void
  valueClassName?: string
  accentBorderClass?: string
}

function KpiBox({
  label,
  value,
  formula,
  tip,
  ctaLabel,
  onAction,
  valueClassName = 'text-navy-ink',
  accentBorderClass = 'border-t-navy-brand',
}: KpiBoxProps) {
  return (
    <div
      className={`flex h-full flex-col justify-between rounded-card border border-t-2 border-line bg-card p-4 shadow-card ${accentBorderClass}`}
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 text-[12px] font-semibold uppercase tracking-wide text-slate">
            {label}
            <HintTip text={tip} />
          </span>
          <p className={`font-mono text-[28px] font-semibold leading-8 tabular-nums text-right ${valueClassName}`}>
            <CountUpNumber value={value} />
          </p>
        </div>
        <p className="mt-2 font-mono text-[12px] font-normal text-slate">{formula}</p>
      </div>
      <div className="mt-4 border-t border-well-line pt-2">
        <button
          type="button"
          onClick={onAction}
          className="inline-flex items-center gap-1 rounded-control px-1.5 py-1 text-[12px] font-semibold text-teal-text transition-colors duration-150 hover:bg-emerald-tint hover:text-navy-ink"
        >
          {ctaLabel}
          <ArrowRight className="h-3.5 w-3.5" aria-hidden />
        </button>
      </div>
    </div>
  )
}

export function Overview() {
  const navigate = useNavigate()
  const metricsQuery = useMetricsQuery()
  const worklistQuery = useWorklistQuery(false)
  const flagshipQuery = usePatientQuery(FLAGSHIP_PATIENT_ID)

  const metrics = metricsQuery.data
  const worklist = worklistQuery.data ?? []

  const cohortStats = useMemo(() => {
    const tierCounts: Record<string, number> = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 }
    const stageCounts: Record<string, number> = { G1: 0, G2: 0, G3a: 0, G3b: 0, G4: 0, G5: 0 }
    for (const item of worklist) {
      const normalizedTier = item.risk_tier === 'MODERATE' ? 'MEDIUM' : item.risk_tier
      tierCounts[normalizedTier] = (tierCounts[normalizedTier] ?? 0) + 1
      stageCounts[item.kdigo_g_stage] = (stageCounts[item.kdigo_g_stage] ?? 0) + 1
    }
    const tierData = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((name) => ({
      name,
      count: tierCounts[name] ?? 0,
    }))
    const stageData = Object.entries(stageCounts)
      .filter(([, count]) => count > 0)
      .map(([name, count]) => ({ name, count }))
    const topFive = [...worklist].sort((a, b) => b.xgb_risk_prob - a.xgb_risk_prob).slice(0, 5)
    return { tierData, stageData, topFive }
  }, [worklist])

  const pendingPreviewPatientIds = useMemo(() => {
    return worklist
      .filter((item) => item.pending_actions_count > 0)
      .slice(0, 4)
      .map((item) => item.patient_id)
  }, [worklist])

  const previewQueries = useQueries({
    queries: pendingPreviewPatientIds.map((pid) => ({
      queryKey: queryKeys.patient(pid),
      queryFn: () => api.patient(pid),
      staleTime: 60_000,
    })),
  })

  const pendingPreviewActions = useMemo<HilAction[]>(() => {
    const actions: HilAction[] = []
    for (const q of previewQueries) {
      if (q.data?.actions) {
        actions.push(...q.data.actions.filter((a) => a.status === 'PENDING_REVIEW'))
      }
    }
    return actions.slice(0, 5)
  }, [previewQueries])

  const actionTotals = useMemo(() => {
    if (!metrics) return null
    const total =
      metrics.approved_actions + metrics.overridden_actions + metrics.rejected_actions + metrics.pending_actions
    if (total === 0) return null
    return {
      total,
      approvedPct: (metrics.approved_actions / total) * 100,
      overriddenPct: (metrics.overridden_actions / total) * 100,
      rejectedPct: (metrics.rejected_actions / total) * 100,
      pendingPct: (metrics.pending_actions / total) * 100,
    }
  }, [metrics])

  return (
    <div className="flex flex-col gap-10">
      {/* SECTION 1: FORMULA STRIP & 5 MINIMAL KPI BOXES */}
      <ScrollReveal>
        <section className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-line pb-3">
            <div className="flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-card px-3 py-1 font-mono text-[12px] font-semibold text-navy-ink">
                ΔeGFR &lt; −5 / yr
                <HintTip text="Flags rapid decline when yearly eGFR drops more than 5.0 mL/min/1.73m²." />
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-card px-3 py-1 font-mono text-[12px] font-semibold text-teal-text">
                eGFR ≥ 60
                <HintTip text="Catches early decline while standard hospital rules stay silent." />
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-card px-3 py-1 font-mono text-[12px] font-semibold text-amber">
                K⁺ ≥ 5.2 · BP ≥ 140/90
                <HintTip text="Medication safety limits checked before ACEi/ARB or SGLT2i review." />
              </span>
            </div>
            <Button variant="outline" onClick={() => navigate('/workbench?rapid=1')}>
              Rapid list
              <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </Button>
          </div>

          {metricsQuery.isLoading ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-32" />
              ))}
            </div>
          ) : metricsQuery.isError ? (
            <EmptyState
              icon={RefreshCw}
              title="Counts unavailable"
              hint={metricsQuery.error instanceof Error ? metricsQuery.error.message : 'Unable to load summary counts.'}
              action={<Button onClick={() => void metricsQuery.refetch()}>Retry</Button>}
            />
          ) : metrics ? (
            <div className="flex flex-col gap-5">
              <div className="grid grid-cols-1 items-stretch gap-4 sm:grid-cols-2 lg:grid-cols-5">
                <KpiBox
                  label="Patients"
                  value={metrics.total_patients}
                  formula="n = active"
                  tip="Total patients currently monitored in the clinic panel."
                  ctaLabel="View"
                  onAction={() => navigate('/workbench')}
                  accentBorderClass="border-t-navy-brand"
                />
                <KpiBox
                  label="Rapid"
                  value={metrics.rapid_progressors}
                  formula="ΔeGFR < −5/yr"
                  tip="Yearly eGFR loss steeper than 5.0 mL/min/1.73m² per year."
                  ctaLabel="View"
                  onAction={() => navigate('/workbench?rapid=1')}
                  valueClassName="text-crimson"
                  accentBorderClass="border-t-crimson"
                />
                <KpiBox
                  label="Early G1–G2"
                  value={metrics.early_stage_silent_progressors}
                  formula="eGFR ≥ 60 & ↓"
                  tip="Early-stage patients declining rapidly while still above the EHR cutoff of 60."
                  ctaLabel="View"
                  onAction={() => navigate('/workbench?tier=SILENT')}
                  valueClassName="text-teal-text"
                  accentBorderClass="border-t-teal"
                />
                <KpiBox
                  label="High Risk"
                  value={metrics.critical_or_high_risk}
                  formula="CRIT + HIGH"
                  tip="Patients scored in the Critical or High risk tiers."
                  ctaLabel="View"
                  onAction={() => navigate('/workbench?tier=CRITICAL')}
                  valueClassName="text-navy-ink"
                  accentBorderClass="border-t-steel-blue"
                />
                <KpiBox
                  label="Pending"
                  value={metrics.pending_actions}
                  formula="Awaiting sign-off"
                  tip="Care recommendations waiting for Nurse or Doctor Approve/Override/Reject."
                  ctaLabel="Review"
                  onAction={() => navigate('/approvals')}
                  valueClassName="text-amber"
                  accentBorderClass="border-t-amber"
                />
              </div>

              {actionTotals ? (
                <div className="border-t border-line pt-3">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[12px]">
                    <span className="inline-flex items-center gap-1.5 font-semibold text-navy-ink">
                      Actions ({actionTotals.total})
                      <HintTip text="Green = Approved · Navy = Overridden · Slate = Rejected · Amber = Pending." />
                    </span>
                    <span className="font-mono tabular-nums text-slate">
                      ✓ {metrics.approved_actions} · ↺ {metrics.overridden_actions} · ✕ {metrics.rejected_actions} · ⏳{' '}
                      {metrics.pending_actions}
                    </span>
                  </div>
                  <div className="flex h-2.5 w-full overflow-hidden rounded-full border border-line bg-card">
                    <div style={{ width: `${actionTotals.approvedPct}%` }} className="bg-teal" title={`Approved: ${metrics.approved_actions}`} />
                    <div style={{ width: `${actionTotals.overriddenPct}%` }} className="bg-navy-brand" title={`Overridden: ${metrics.overridden_actions}`} />
                    <div style={{ width: `${actionTotals.rejectedPct}%` }} className="bg-slate-blue" title={`Rejected: ${metrics.rejected_actions}`} />
                    <div style={{ width: `${actionTotals.pendingPct}%` }} className="bg-amber" title={`Pending: ${metrics.pending_actions}`} />
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}
        </section>
      </ScrollReveal>

      {/* SECTION 2: TREND & DISTRIBUTION (8/4 SPLIT) */}
      <ScrollReveal delayMs={40}>
        <section>
          <SectionHeading title="Trend & Distribution" />
          <div className="grid grid-cols-1 items-stretch gap-6 xl:grid-cols-12">
            <Card variant="static" className="h-full xl:col-span-8">
              <CardHeader
                title={`eGFR vs. 60 (${FLAGSHIP_PATIENT_ID})`}
                action={
                  <Link
                    to={`/workbench/${FLAGSHIP_PATIENT_ID}`}
                    className={buttonClass('outline', 'h-8 px-3 text-[12px]')}
                  >
                    Chart →
                  </Link>
                }
              />
              <div className="flex-1 p-6">
                {flagshipQuery.isLoading ? (
                  <Skeleton className="h-[380px]" />
                ) : flagshipQuery.isError ? (
                  <EmptyState
                    icon={Activity}
                    title="Chart unavailable"
                    hint="Unable to load patient trend."
                    action={<Button onClick={() => void flagshipQuery.refetch()}>Retry</Button>}
                  />
                ) : flagshipQuery.data ? (
                  <TrajectoryChart
                    labs={flagshipQuery.data.lab_history}
                    rapid={flagshipQuery.data.trend_report.is_rapid_progressor}
                    slope={flagshipQuery.data.trend_report.longitudinal_metrics.egfr_slope_annualized}
                    method={flagshipQuery.data.trend_report.longitudinal_metrics.egfr_slope_method}
                    volatility={flagshipQuery.data.trend_report.longitudinal_metrics.egfr_volatility_std}
                    chartHeightClass="min-h-[380px] h-[380px]"
                    compactFooter
                  />
                ) : (
                  <EmptyState icon={Activity} title="No data" hint="Connect backend." />
                )}
              </div>
            </Card>

            <Card variant="static" className="h-full xl:col-span-4">
              <CardHeader title="Distribution" />
              <div className="flex flex-1 flex-col justify-between gap-6 p-6">
                <div className="min-w-0">
                  <p className="mb-2 inline-flex items-center gap-1.5 text-[12px] font-semibold uppercase tracking-wide text-slate">
                    Tier
                    <HintTip text="Count of patients grouped by overall kidney risk level." />
                  </p>
                  <div className="h-44 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={cohortStats.tierData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                        <CartesianGrid stroke={tokens.wellLine} strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" tick={{ fill: tokens.mutedInk, fontSize: 12 }} interval={0} />
                        <YAxis tick={{ fill: tokens.mutedInk, fontSize: 12 }} allowDecimals={false} />
                        <Tooltip
                          cursor={{ fill: 'rgba(13, 148, 136, 0.08)' }}
                          contentStyle={{
                            borderRadius: 8,
                            fontSize: 12,
                            border: `1px solid ${tokens.line}`,
                            backgroundColor: tokens.card,
                            color: tokens.navyInk,
                          }}
                        />
                        <Bar dataKey="count" fill={tokens.navyBrand} radius={[6, 6, 0, 0]} isAnimationActive={false} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="min-w-0 border-t border-well-line pt-4">
                  <p className="mb-2 inline-flex items-center gap-1.5 text-[12px] font-semibold uppercase tracking-wide text-slate">
                    Stage
                    <HintTip text="KDIGO eGFR stages: G1 (≥90), G2 (60–89), G3a (45–59), G3b (30–44), G4 (15–29), G5 (<15)." />
                  </p>
                  <div className="h-44 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={cohortStats.stageData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                        <CartesianGrid stroke={tokens.wellLine} strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" tick={{ fill: tokens.mutedInk, fontSize: 12 }} />
                        <YAxis tick={{ fill: tokens.mutedInk, fontSize: 12 }} allowDecimals={false} />
                        <Tooltip
                          cursor={{ fill: 'rgba(13, 148, 136, 0.08)' }}
                          contentStyle={{
                            borderRadius: 8,
                            fontSize: 12,
                            border: `1px solid ${tokens.line}`,
                            backgroundColor: tokens.card,
                            color: tokens.navyInk,
                          }}
                        />
                        <Bar dataKey="count" fill={tokens.accentTeal} radius={[6, 6, 0, 0]} isAnimationActive={false} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </section>
      </ScrollReveal>

      {/* SECTION 3: PRIORITY LISTS (7/5 SPLIT, DENSE 40px ROWS) */}
      <ScrollReveal delayMs={60}>
        <section>
          <SectionHeading title="Priority & Queue" />
          <div className="grid grid-cols-1 items-stretch gap-6 xl:grid-cols-12">
            <Card variant="static" className="h-full xl:col-span-7">
              <CardHeader
                title="Top 5 Risk"
                action={
                  <Link to="/workbench" className="text-[12px] font-semibold text-teal-text hover:underline">
                    All →
                  </Link>
                }
              />
              <div className="flex-1 overflow-x-auto">
                {worklistQuery.isLoading ? (
                  <div className="p-4">
                    <Skeleton className="h-48" />
                  </div>
                ) : cohortStats.topFive.length === 0 ? (
                  <EmptyState icon={Activity} title="No patients" hint="Verify connection." />
                ) : (
                  <table className="w-full border-collapse text-left text-[14px]">
                    <thead className="sticky top-0 bg-well text-[12px] font-semibold uppercase tracking-wide text-slate">
                      <tr className="border-b border-line">
                        <th className="px-4 py-2 font-semibold">Patient</th>
                        <th className="px-3 py-2 font-semibold">Stage</th>
                        <th className="px-3 py-2 text-right font-semibold">eGFR</th>
                        <th className="px-3 py-2 text-right font-semibold">Δ/yr</th>
                        <th className="px-4 py-2 text-right font-semibold">Risk</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-well-line">
                      {cohortStats.topFive.map((item) => (
                        <tr
                          key={item.patient_id}
                          onClick={() => navigate(`/workbench/${item.patient_id}`)}
                          className="h-10 transition-colors duration-150 hover:bg-hover-tint"
                        >
                          <td className="px-4 py-2">
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-navy-ink">
                                {item.patient_name || item.patient_id}
                              </span>
                              <span className="font-mono text-[12px] text-slate">{item.patient_id}</span>
                              <RiskBadge tier={item.risk_tier} />
                            </div>
                          </td>
                          <td className="px-3 py-2 font-mono text-[12px] text-body">
                            {item.age}
                            {formatSex(item.sex)[0]} · {item.kdigo_g_stage}/{item.kdigo_a_stage}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-[14px] tabular-nums text-navy-ink">
                            {formatEgfr(item.latest_egfr)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-[12px] tabular-nums text-crimson">
                            {item.egfr_slope > 0 ? '+' : ''}
                            {item.egfr_slope.toFixed(1)}
                          </td>
                          <td className="px-4 py-2 text-right font-mono text-[14px] font-semibold tabular-nums text-navy-ink">
                            {formatProb(item.xgb_risk_prob)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </Card>

            <Card variant="static" className="h-full xl:col-span-5">
              <CardHeader
                title="Pending Actions"
                action={
                  <Link to="/approvals" className="text-[12px] font-semibold text-teal-text hover:underline">
                    Queue →
                  </Link>
                }
              />
              <div className="flex-1 divide-y divide-well-line">
                {worklistQuery.isLoading ? (
                  <div className="p-4">
                    <Skeleton className="h-48" />
                  </div>
                ) : pendingPreviewActions.length === 0 ? (
                  <EmptyState icon={ClipboardCheck} title="Queue clear" hint="No pending reviews." />
                ) : (
                  pendingPreviewActions.map((act) => (
                    <button
                      key={act.action_id}
                      type="button"
                      onClick={() => navigate(`/workbench/${act.patient_id}`)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left transition-colors duration-150 hover:bg-hover-tint"
                    >
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-[12px] font-semibold text-navy-brand">
                            {act.patient_id}
                          </span>
                          <PriorityBadge priority={act.priority} />
                        </div>
                        <p className="mt-0.5 truncate text-[14px] font-normal text-navy-ink">
                          {act.action_title}
                        </p>
                      </div>
                      <span className="shrink-0 font-mono text-[12px] font-semibold text-amber" title="Pending review">
                        ⏳
                      </span>
                    </button>
                  ))
                )}
              </div>
            </Card>
          </div>
        </section>
      </ScrollReveal>
    </div>
  )
}
