import { useQueryClient } from '@tanstack/react-query'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BookOpen,
  CalendarClock,
  ClipboardCheck,
  FileDown,
  FlaskConical,
  History,
  MessageSquarePlus,
  Pin,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  TrendingUp,
} from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { authApi, type PatientNote } from '../../api/auth'
import { useAuditQuery, usePatientQuery } from '../../api/queries'
import type { Medication, PatientDetail, WorklistItem } from '../../api/types'
import { useAuth } from '../../context/AuthContext'
import { useOnline } from '../../context/ConnectivityContext'
import { useToast } from '../../context/ToastContext'
import { formatDateTime, formatNumber, formatPercentPoints, formatProb, formatSex } from '../../lib/format'
import { recordRecentPatient, usePatientLists } from '../../lib/patientLists'
import { generatePatientClinicalPdf } from '../../lib/pdfReport'
import { isSilentProgressor } from '../../lib/risk'
import { DecisionCard } from '../actions/DecisionCard'
import { ShapChart } from '../charts/ShapChart'
import { TrajectoryChart } from '../charts/TrajectoryChart'
import { RiskBadge, StatusBadge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/EmptyState'
import { ScrollReveal } from '../ui/ScrollReveal'
import { SectionHeading } from '../ui/SectionHeading'
import { Skeleton } from '../ui/Skeleton'
import { cn } from '../ui/cn'
import { EvidenceList } from './EvidenceList'
import { LabHistoryTable } from './LabHistoryTable'
import { LabIngestModal } from './LabIngestModal'

export interface FlashState {
  risk: boolean
  slope: boolean
}

type SectionId = 'summary' | 'trends' | 'drivers' | 'actions' | 'evidence' | 'labs'

const SECTIONS: Array<{ id: SectionId; label: string }> = [
  { id: 'summary', label: 'Summary' },
  { id: 'trends', label: 'Trends' },
  { id: 'drivers', label: 'Key Factors' },
  { id: 'actions', label: 'Care Actions' },
  { id: 'evidence', label: 'Guidelines' },
  { id: 'labs', label: 'Labs' },
]

function MedPill({ med }: { med: Medication }) {
  if (!med.is_active) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-well px-2.5 py-0.5 text-xs text-slate">
        {med.medication_name} · inactive
      </span>
    )
  }
  if (med.category === 'NEPHROTOXIC_NSAID') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-crimson-border bg-crimson-tint px-2.5 py-0.5 text-xs font-semibold text-crimson">
        <AlertTriangle className="h-3 w-3 shrink-0" aria-hidden />
        {med.medication_name} · Kidney Risk
      </span>
    )
  }
  if (med.category === 'RENAL_PROTECTIVE_RAAS' || med.category === 'RENAL_PROTECTIVE_SGLT2I') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald/25 bg-emerald-tint px-2.5 py-0.5 text-xs font-medium text-emerald">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald" aria-hidden />
        {med.medication_name} · Protective
      </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-well px-2.5 py-0.5 text-xs text-navy-ink">
      {med.medication_name}
    </span>
  )
}

function CanvasBody({
  patient,
  flash,
  onIngested,
}: {
  patient: PatientDetail
  flash: FlashState
  onIngested: (item: WorklistItem) => void
}) {
  const online = useOnline()
  const { user } = useAuth()
  const { push } = useToast()
  const { pinned, togglePin } = usePatientLists()
  const [ingestOpen, setIngestOpen] = useState(false)
  const [activeSection, setActiveSection] = useState<SectionId>('summary')
  const [notes, setNotes] = useState<PatientNote[]>([])
  const [noteDraft, setNoteDraft] = useState('')
  const [savingNote, setSavingNote] = useState(false)

  const sectionRefs = useRef<Record<SectionId, HTMLElement | null>>({
    summary: null,
    trends: null,
    drivers: null,
    actions: null,
    evidence: null,
    labs: null,
  })

  useEffect(() => {
    recordRecentPatient(patient.patient_id)
    authApi
      .listNotes(patient.patient_id)
      .then(setNotes)
      .catch(() => setNotes([]))
  }, [patient.patient_id])

  useEffect(() => {
    const onOpenIngest = () => setIngestOpen(true)
    window.addEventListener('nephropulse:open-lab-ingest', onOpenIngest)
    return () => window.removeEventListener('nephropulse:open-lab-ingest', onOpenIngest)
  }, [])

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]
        const id = visible?.target.getAttribute('data-section') as SectionId | null
        if (id) setActiveSection(id)
      },
      { rootMargin: '-25% 0px -55% 0px', threshold: [0.1, 0.35] },
    )
    for (const key of Object.keys(sectionRefs.current) as SectionId[]) {
      const el = sectionRefs.current[key]
      if (el) observer.observe(el)
    }
    return () => observer.disconnect()
  }, [patient.patient_id])

  const scrollTo = (id: SectionId) => {
    setActiveSection(id)
    sectionRefs.current[id]?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const handleAddNote = async (e: FormEvent) => {
    e.preventDefault()
    if (!noteDraft.trim()) return
    setSavingNote(true)
    try {
      const created = await authApi.addNote(patient.patient_id, noteDraft.trim())
      setNotes((curr) => [created, ...curr])
      setNoteDraft('')
      push('Clinical note shared with care team.', 'success')
    } catch {
      push('Could not save clinical note.', 'error')
    } finally {
      setSavingNote(false)
    }
  }

  const auditQuery = useAuditQuery(patient.patient_id, 50)
  const patientAuditRows = (auditQuery.data ?? []).filter((entry) => entry.patient_id === patient.patient_id)
  const clinicianStamp = user ? `${user.clinician_id} · ${user.full_name} (${user.role})` : 'RN-104'

  const trend = patient.trend_report
  const metrics = trend.longitudinal_metrics
  const comorbidities = [
    patient.has_diabetes ? 'Diabetes' : null,
    patient.has_hypertension ? 'Hypertension' : null,
    patient.prior_aki ? 'Prior AKI' : null,
  ].filter((item): item is string => Boolean(item))

  const sortedLabs = [...patient.lab_history].sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
  const latestLab = sortedLabs[sortedLabs.length - 1]
  const latestK = latestLab?.potassium ?? null
  const latestSbp = latestLab?.systolic_bp ?? null
  const latestDbp = latestLab?.diastolic_bp ?? null
  const latestHba1c = latestLab?.hba1c ?? null
  const highK = latestK !== null && latestK > 5.0
  const highBp = (latestSbp !== null && latestSbp >= 140) || (latestDbp !== null && latestDbp >= 90)
  const allergies = patient.allergies ?? []
  const displayName = patient.patient_name || patient.patient_id
  const followupLabel = patient.next_followup_label || 'Unscheduled'
  const rapidSlope = metrics.egfr_slope_annualized < -5
  const signedSlopeShort = `${metrics.egfr_slope_annualized > 0 ? '+' : ''}${metrics.egfr_slope_annualized.toFixed(1)} mL/min/yr`
  const silentProgressor = isSilentProgressor(trend.is_rapid_progressor, trend.latest_egfr)
  const isPinned = pinned.includes(patient.patient_id)
  const missedSilent = trend.is_rapid_progressor && patient.kfre_result.risk_5yr_pct < 15
  const isAlertCrimson =
    patient.risk_tier === 'CRITICAL' ||
    rapidSlope ||
    patient.medications.some((m) => m.is_active && m.category === 'NEPHROTOXIC_NSAID')

  const handleDownloadPdf = () => {
    try {
      generatePatientClinicalPdf(patient, clinicianStamp, patientAuditRows, notes)
      push(`Clinical report downloaded for ${patient.patient_id}`, 'success')
    } catch {
      push(`Could not generate PDF report for ${patient.patient_id}`, 'error')
    }
  }

  return (
    <div key={patient.patient_id} className="np-route-enter flex flex-col gap-8">
      {/* Permanently Sticky Workbench Sub-Tab Bar (locks cleanly at top when scrolling) */}
      <nav
        aria-label="Patient sections"
        className="sticky top-3 z-[35] flex items-center justify-between gap-2 overflow-x-auto rounded-card border border-line bg-card/95 px-4 shadow-card backdrop-blur-md"
      >
        <div className="flex items-center gap-5">
          {SECTIONS.map((sec) => {
            const active = activeSection === sec.id
            return (
              <button
                key={sec.id}
                type="button"
                onClick={() => scrollTo(sec.id)}
                className={cn(
                  'relative shrink-0 py-3 text-xs font-medium transition-colors sm:text-sm',
                  active ? 'font-semibold text-navy-brand' : 'text-slate hover:text-navy-ink',
                )}
              >
                {sec.label}
                {active ? (
                  <span
                    aria-hidden
                    className="absolute bottom-0 left-0 right-0 h-[2.5px] rounded-t-full bg-navy-brand"
                  />
                ) : null}
              </button>
            )
          })}
        </div>
        <button
          type="button"
          onClick={() => togglePin(patient.patient_id)}
          className={cn(
            'hidden shrink-0 items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium transition-colors sm:inline-flex',
            isPinned ? 'bg-ice-blue/70 text-navy-ink' : 'text-slate hover:bg-well',
          )}
        >
          <Pin className="h-3.5 w-3.5" aria-hidden />
          {isPinned ? 'Pinned' : 'Pin'}
        </button>
      </nav>

      {silentProgressor ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-card border border-navy-brand bg-navy-brand px-5 py-3 shadow-card">
          <div className="flex items-center gap-2.5 text-xs sm:text-sm">
            <Sparkles className="h-4 w-4 shrink-0 text-ice-blue" aria-hidden />
            <span className="font-semibold text-white">Early Rapid Decline</span>
            <span className="font-mono text-ice-blue">
              eGFR {formatNumber(trend.latest_egfr, 1)} · Slope {metrics.egfr_slope_annualized.toFixed(1)}/yr
            </span>
          </div>
          <span className="rounded-full border border-ice-blue/40 bg-white/15 px-3 py-0.5 font-mono text-xs font-semibold text-white">
            Early Stage
          </span>
        </div>
      ) : null}

      {/* SECTION 1: SUMMARY */}
      <section
        ref={(el) => {
          sectionRefs.current.summary = el
        }}
        data-section="summary"
        className="scroll-mt-[76px]"
      >
        <ScrollReveal>
          <SectionHeading
            icon={Activity}
            title="Clinical Summary"
            subtitle="Kidney risk score, 5-year baseline, and active medications"
          />
          <Card variant="elevated" className="p-6">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-well-line pb-5">
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <h3 className="font-display text-xl font-bold tracking-tight text-navy-ink">{displayName}</h3>
                  <span className="font-mono text-xs font-medium text-slate">{patient.patient_id}</span>
                  <RiskBadge tier={patient.risk_tier} />
                  {trend.acute_scr_spike ? (
                    <span className="inline-flex items-center gap-1 rounded-full border border-crimson-border bg-crimson-tint px-2.5 py-0.5 text-xs font-semibold text-crimson">
                      <AlertTriangle className="h-3 w-3 shrink-0" aria-hidden />
                      ACUTE CREATININE SPIKE
                    </span>
                  ) : null}
                </div>
                <p className="mt-1.5 text-sm text-slate">
                  {patient.age}yo {formatSex(patient.sex)} · BMI{' '}
                  <span className="font-mono tabular-nums text-navy-ink">{formatNumber(patient.bmi, 1)}</span> · Stage{' '}
                  <span className="font-mono font-medium text-navy-ink">
                    {trend.latest_g_stage}/{trend.latest_a_stage}
                  </span>
                  {comorbidities.length > 0 ? ` · ${comorbidities.join(', ')}` : ''}
                </p>

                {/* Allergies & Next Follow-Up Strip */}
                <div className="mt-2.5 flex flex-wrap items-center gap-2">
                  {allergies.length > 0 ? (
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-crimson-border bg-crimson-tint px-2.5 py-0.5 text-xs font-semibold text-crimson">
                      <span className="h-1.5 w-1.5 rounded-full bg-crimson" aria-hidden />
                      Allergies: {allergies.join(', ')}
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-well px-2.5 py-0.5 text-xs font-medium text-slate">
                      <span className="h-1.5 w-1.5 rounded-full bg-slate" aria-hidden />
                      NKDA — No Known Drug Allergies
                    </span>
                  )}

                  <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-well px-2.5 py-0.5 text-xs font-medium text-navy-brand">
                    <CalendarClock className="h-3.5 w-3.5" aria-hidden />
                    Next Follow-Up: <span className="font-semibold text-navy-ink">{followupLabel}</span>
                  </span>

                  {patient.entered_by_name ? (
                    <span className="text-xs text-slate">
                      Entered by <strong className="text-navy-ink">{patient.entered_by_name}</strong> ({patient.entered_by_role})
                    </span>
                  ) : null}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <Link
                  to={`/patient/${patient.patient_id}`}
                  className="inline-flex h-9 items-center gap-1 rounded-xl border border-line bg-well px-3 text-xs font-semibold text-navy-brand hover:border-steel-blue hover:bg-chip-bg"
                >
                  Full Record
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
                </Link>
                <Button onClick={handleDownloadPdf} className="h-9 px-3.5 text-xs sm:text-sm">
                  <FileDown className="h-4 w-4" aria-hidden />
                  Download Report
                </Button>
                <Button
                  variant="outline"
                  disabled={!online}
                  onClick={() => setIngestOpen(true)}
                  className="h-9 px-3.5 text-xs sm:text-sm"
                >
                  <FlaskConical className="h-4 w-4" aria-hidden />
                  Add New Lab Result
                </Button>
              </div>
            </div>

            {/* Medication Safety Vitals Strip (K+, BP, HbA1c) */}
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <span
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold',
                  highK
                    ? 'border-crimson-border bg-crimson-tint text-crimson'
                    : 'border-line bg-well text-navy-ink',
                )}
              >
                K+ <span className="font-mono tabular-nums">{latestK !== null ? `${latestK.toFixed(1)} mEq/L` : '—'}</span>
                {highK ? '· High' : ''}
              </span>
              <span
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold',
                  highBp
                    ? 'border-amber-border bg-amber-tint text-amber'
                    : 'border-line bg-well text-navy-ink',
                )}
              >
                BP{' '}
                <span className="font-mono tabular-nums">
                  {latestSbp !== null && latestDbp !== null ? `${Math.round(latestSbp)}/${Math.round(latestDbp)} mmHg` : '—'}
                </span>
                {highBp ? '· Elevated' : ''}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-xl border border-line bg-well px-3 py-1.5 text-xs font-semibold text-navy-ink">
                HbA1c <span className="font-mono tabular-nums">{latestHba1c !== null ? `${latestHba1c.toFixed(1)}%` : '—'}</span>
              </span>
            </div>

            <div className="np-well mt-5 grid grid-cols-1 gap-4 rounded-card p-5 sm:grid-cols-3">
              <div>
                <p className="text-xs font-medium text-slate">Kidney Risk Score</p>
                <p
                  className={cn(
                    'mt-1 font-mono text-2xl font-bold tabular-nums',
                    patient.risk_tier === 'CRITICAL' ? 'text-crimson' : 'text-navy-ink',
                    flash.risk ? 'flash-value' : '',
                  )}
                >
                  {formatProb(patient.xgb_risk_prob)}
                </p>
                <p className="mt-0.5 text-xs text-slate">Risk Tier: {patient.risk_tier}</p>
              </div>

              <div className="sm:border-l sm:border-line sm:pl-5">
                <p className="text-xs font-medium text-slate">Standard KFRE 5-Year</p>
                <p className="mt-1 font-mono text-2xl font-bold tabular-nums text-navy-brand">
                  {formatPercentPoints(patient.kfre_result.risk_5yr_pct)}
                </p>
                <p className="mt-0.5 text-xs text-slate">
                  {patient.kfre_result.kfre_tier}
                  {missedSilent ? ' · Missed early decline' : ''}
                </p>
              </div>

              <div className="sm:border-l sm:border-line sm:pl-5">
                <p className="text-xs font-medium text-slate">Annual eGFR Change</p>
                <p
                  className={cn(
                    'mt-1 font-mono text-2xl font-bold tabular-nums',
                    rapidSlope ? 'text-crimson' : 'text-navy-brand',
                    flash.slope ? 'flash-value' : '',
                  )}
                >
                  {signedSlopeShort}
                </p>
                <p className="mt-0.5 text-xs text-slate">Rapid threshold: &gt; 5.0/yr</p>
              </div>
            </div>

            <div
              className={cn(
                'mt-5 rounded-card border border-line border-l-4 bg-well/55 p-4',
                isAlertCrimson ? 'border-l-crimson' : 'border-l-navy-brand',
              )}
            >
              <p className="text-sm leading-relaxed text-body">{trend.clinical_alert_summary}</p>
              <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-line/60 pt-3">
                {patient.medications.length === 0 ? (
                  <span className="text-xs text-slate">No active medications recorded</span>
                ) : (
                  patient.medications.map((med) => (
                    <MedPill key={`${med.medication_name}-${med.prescribed_date}`} med={med} />
                  ))
                )}
              </div>
            </div>
          </Card>
        </ScrollReveal>
      </section>

      {/* SECTION 2 & 3: TRENDS + KEY FACTORS */}
      <div className="grid grid-cols-1 items-stretch gap-6 xl:grid-cols-12">
        <section
          ref={(el) => {
            sectionRefs.current.trends = el
          }}
          data-section="trends"
          className="flex scroll-mt-[76px] flex-col xl:col-span-6"
        >
          <ScrollReveal className="flex h-full flex-col">
            <SectionHeading
              icon={TrendingUp}
              title="Kidney Lab Trends"
              subtitle={`Stage ${trend.latest_g_stage}/${trend.latest_a_stage} vs. eGFR 60 line`}
            />
            <Card variant="static" className="flex-1">
              <CardHeader title="eGFR & UACR History" hint={`Risk Category: ${trend.kdigo_composite_risk}`} />
              <div className="flex-1 p-6">
                <TrajectoryChart
                  labs={patient.lab_history}
                  rapid={trend.is_rapid_progressor}
                  slope={metrics.egfr_slope_annualized}
                  method={metrics.egfr_slope_method}
                  volatility={metrics.egfr_volatility_std}
                  compactFooter
                />
              </div>
            </Card>
          </ScrollReveal>
        </section>

        <section
          ref={(el) => {
            sectionRefs.current.drivers = el
          }}
          data-section="drivers"
          className="flex scroll-mt-[76px] flex-col xl:col-span-6"
        >
          <ScrollReveal delayMs={60} className="flex h-full flex-col">
            <SectionHeading
              icon={Activity}
              title="Key Risk Factors"
              subtitle="Clinical measures raising or lowering risk"
            />
            <Card variant="static" className="flex-1">
              <CardHeader title="Factor Contribution" hint="Higher right raises risk; left is protective" />
              <div className="flex-1 p-6">
                <ShapChart
                  riskDrivers={patient.shap_explanation.top_risk_drivers}
                  protectiveDrivers={patient.shap_explanation.top_protective_drivers}
                  baseValue={patient.shap_explanation.base_value_logit}
                  predicted={patient.shap_explanation.predicted_risk_prob}
                />
              </div>
            </Card>
          </ScrollReveal>
        </section>
      </div>

      {/* SECTION 4: CARE ACTIONS */}
      <section
        ref={(el) => {
          sectionRefs.current.actions = el
        }}
        data-section="actions"
        className="scroll-mt-[76px]"
      >
        <ScrollReveal>
          <SectionHeading
            icon={ClipboardCheck}
            title="Care Actions"
            subtitle="Clinician sign-off required before any order proceeds"
            right={
              <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-card px-3 py-1 text-xs font-medium text-navy-brand">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald" aria-hidden />
                Review Required
              </span>
            }
          />
          <div className="flex flex-col gap-4">
            {patient.actions.length === 0 ? (
              <EmptyState
                icon={ClipboardCheck}
                title="No pending care actions"
                hint="All recommended actions for this patient are complete."
              />
            ) : (
              patient.actions.map((action, idx) => (
                <DecisionCard key={action.action_id} action={action} index={idx} />
              ))
            )}
          </div>
        </ScrollReveal>
      </section>

      {/* SECTION 5: CLINICAL GUIDELINES */}
      <section
        ref={(el) => {
          sectionRefs.current.evidence = el
        }}
        data-section="evidence"
        className="scroll-mt-[76px]"
      >
        <ScrollReveal>
          <SectionHeading
            icon={BookOpen}
            title="Clinical Guidelines"
            subtitle="Supporting KDIGO care standards and suggested orders"
          />
          <EvidenceList citations={patient.citations} />
        </ScrollReveal>
      </section>

      {/* SECTION 6: LABS, SHARED NOTES & AUDIT */}
      <section
        ref={(el) => {
          sectionRefs.current.labs = el
        }}
        data-section="labs"
        className="scroll-mt-[76px]"
      >
        <ScrollReveal>
          <SectionHeading
            icon={History}
            title="Labs & Clinical Notes"
            subtitle="Lab timeline, shared team notes, and review history"
          />
          <div className="flex flex-col gap-6">
            <Card variant="static" className="p-6">
              <LabHistoryTable labs={patient.lab_history} />
            </Card>

            {/* Shared Nurse / Doctor Notes */}
            <Card variant="static" className="p-6">
              <div className="mb-3 flex items-center gap-2">
                <MessageSquarePlus className="h-4 w-4 text-navy-brand" aria-hidden />
                <h3 className="font-display text-lg font-bold text-navy-ink">Shift Handover Notes</h3>
              </div>
              <form onSubmit={(e) => void handleAddNote(e)} className="flex flex-col gap-2 sm:flex-row">
                <input
                  value={noteDraft}
                  onChange={(e) => setNoteDraft(e.target.value)}
                  placeholder="Add a clinical note visible to Nurses and Doctors..."
                  className="h-10 flex-1 rounded-xl px-3.5 text-sm"
                />
                <Button type="submit" loading={savingNote} disabled={!online || !noteDraft.trim()} className="h-10">
                  Add Note
                </Button>
              </form>
              <div className="mt-4 space-y-2.5">
                {notes.length === 0 ? (
                  <p className="text-xs text-slate">No shared notes recorded yet for {patient.patient_id}.</p>
                ) : (
                  notes.map((n) => (
                    <div key={n.id} className="rounded-xl border border-line bg-well px-4 py-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-navy-ink">
                          {n.entered_by_name} · <span className="text-navy-brand">{n.entered_by_role}</span> (
                          <span className="font-mono">{n.entered_by_id}</span>)
                        </span>
                        <span className="font-mono text-slate">{formatDateTime(n.created_at)}</span>
                      </div>
                      <p className="mt-1.5 text-sm text-body">{n.note_text}</p>
                    </div>
                  ))
                )}
              </div>
            </Card>

            <Card variant="static" className="p-6">
              <h3 className="mb-3 font-display text-lg font-bold text-navy-ink">Review History</h3>
              {patientAuditRows.length === 0 ? (
                <p className="rounded-xl border border-line bg-well px-4 py-3 text-xs text-slate">
                  No reviews logged yet for {patient.patient_id}.
                </p>
              ) : (
                <div className="overflow-x-auto rounded-card border border-line bg-card">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead className="bg-well text-navy-ink">
                      <tr className="border-b border-line">
                        <th className="px-4 py-2.5 font-semibold">Timestamp</th>
                        <th className="px-4 py-2.5 font-semibold">Action ID</th>
                        <th className="px-4 py-2.5 font-semibold">Decision</th>
                        <th className="px-4 py-2.5 font-semibold">Reviewed By</th>
                        <th className="px-4 py-2.5 font-semibold">Notes</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-well-line">
                      {patientAuditRows.map((entry) => (
                        <tr key={entry.id}>
                          <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate">
                            {formatDateTime(entry.timestamp)}
                          </td>
                          <td className="px-4 py-2.5 font-mono text-navy-ink">{entry.action_id}</td>
                          <td className="px-4 py-2.5">
                            <div className="flex items-center gap-1.5">
                              <StatusBadge status={entry.previous_status} />
                              <span className="text-slate">→</span>
                              <StatusBadge status={entry.new_status} />
                            </div>
                          </td>
                          <td className="px-4 py-2.5 font-mono font-medium text-navy-brand">{entry.actor_nurse_id}</td>
                          <td className="px-4 py-2.5 text-body">
                            {entry.override_reason ? <span className="font-semibold">[{entry.override_reason}] </span> : null}
                            {entry.notes || '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </div>
        </ScrollReveal>
      </section>

      <LabIngestModal
        open={ingestOpen}
        patientId={patient.patient_id}
        latest={sortedLabs[sortedLabs.length - 1]}
        onClose={() => setIngestOpen(false)}
        onScored={onIngested}
      />
    </div>
  )
}

export function PatientCanvas({
  patientId,
  flash,
  onIngested,
}: {
  patientId: string | undefined
  flash: FlashState
  onIngested: (item: WorklistItem, before: { risk: number; slope: number }) => void
}) {
  const query = usePatientQuery(patientId)
  const queryClient = useQueryClient()
  const { push } = useToast()

  if (!patientId) {
    return (
      <EmptyState
        icon={Stethoscope}
        title="Select a patient"
        hint="Choose a patient from the list on the left."
      />
    )
  }

  if (query.isLoading) {
    return (
      <div className="flex flex-col gap-6">
        <Skeleton className="h-44" />
        <Skeleton className="h-96" />
      </div>
    )
  }

  if (query.isError || !query.data) {
    return (
      <EmptyState
        icon={Stethoscope}
        title="Record unavailable"
        hint={query.error instanceof Error ? query.error.message : 'This patient could not be loaded.'}
        action={<Button onClick={() => void query.refetch()}>Try again</Button>}
      />
    )
  }

  const patient = query.data
  return (
    <CanvasBody
      patient={patient}
      flash={flash}
      onIngested={(item) => {
        const before = {
          risk: patient.xgb_risk_prob,
          slope: patient.trend_report.longitudinal_metrics.egfr_slope_annualized,
        }
        onIngested(item, before)
        void queryClient.invalidateQueries({ queryKey: ['patient', patient.patient_id] })
        void queryClient.invalidateQueries({ queryKey: ['worklist'] })
        void queryClient.invalidateQueries({ queryKey: ['metrics'] })
        const riskChanged = item.xgb_risk_prob !== before.risk
        const slopeChanged = item.egfr_slope !== before.slope
        push(
          riskChanged || slopeChanged
            ? `New lab result recorded for ${patient.patient_id}. Risk updated.`
            : `New lab result recorded for ${patient.patient_id}.`,
          'success',
        )
      }}
    />
  )
}
