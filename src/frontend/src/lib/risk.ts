import { EGFR_EHR_ALERT, RAPID_PROGRESSION_LOSS } from '../constants'
import type { LabEvent, RiskTier } from '../api/types'
import { formatDate, formatEgfr, formatSlope } from './format'

export function isSilentProgressor(isRapid: boolean, latestEgfr: number): boolean {
  return isRapid && latestEgfr >= EGFR_EHR_ALERT
}

export function slopeIsRapid(slope: number): boolean {
  return slope < -RAPID_PROGRESSION_LOSS
}

export interface TrajectoryPoint {
  id: string
  dateLabel: string
  isoDate: string
  scr: number
  egfr: number
  uacr: number | null
  gStage: string
  aStage: string
}

export function toTrajectoryPoints(labs: LabEvent[]): TrajectoryPoint[] {
  return [...labs]
    .sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
    .map((lab) => ({
      id: lab.lab_event_id,
      dateLabel: formatDate(lab.measurement_date),
      isoDate: lab.measurement_date,
      scr: lab.serum_creatinine,
      egfr: lab.egfr_calculated,
      uacr: lab.uacr,
      gStage: lab.kdigo_g_stage,
      aStage: lab.kdigo_a_stage,
    }))
}

/**
 * Explains whether a threshold-only EHR rule (eGFR 60) would have fired.
 * Uses the recorded series only — it does not recompute a slope.
 */
export function trajectoryCaption(labs: LabEvent[], slope: number): string {
  const points = toTrajectoryPoints(labs)
  if (points.length === 0) return 'No lab history has been recorded for this patient.'
  const slopeText = formatSlope(slope)
  const allAbove = points.every((point) => point.egfr >= EGFR_EHR_ALERT)
  if (allAbove) {
    return `Missed by standard EHR rules. Every eGFR point stays at or above ${EGFR_EHR_ALERT}, so a threshold-only alert would stay silent. Theil-Sen slope ${slopeText}.`
  }
  const above = points.filter((point) => point.egfr >= EGFR_EHR_ALERT)
  const first = points[0]
  const lastAbove = above[above.length - 1]
  if (first && lastAbove) {
    return `Missed by standard EHR rules while eGFR stayed at or above ${EGFR_EHR_ALERT}: ${formatEgfr(first.egfr)} on ${first.dateLabel} through ${formatEgfr(lastAbove.egfr)} on ${lastAbove.dateLabel}. Later visits cross the alert line. Full-series slope ${slopeText}.`
  }
  return `Latest eGFR is below the standard EHR alert line of ${EGFR_EHR_ALERT}. Full-series slope ${slopeText}.`
}

const TIER_RANK: Record<string, number> = {
  CRITICAL: 0,
  HIGH: 1,
  MEDIUM: 2,
  MODERATE: 3,
  LOW: 4,
}

export function compareRiskTier(a: RiskTier, b: RiskTier): number {
  return (TIER_RANK[a] ?? 9) - (TIER_RANK[b] ?? 9)
}
