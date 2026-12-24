const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const

const METRIC_LABELS: Record<string, string> = {
  roc_auc: 'ROC AUC',
  pr_auc: 'PR AUC',
  f1: 'F1',
  early_stage_recall: 'Early-stage recall',
  brier_score: 'Brier score',
  recall: 'Recall',
  precision: 'Precision',
}

/** `12 Mar 2026` from an ISO date or timestamp, without timezone day-shift. */
export function formatDate(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso)
  if (!match) return iso
  const month = MONTHS[Number(match[2]) - 1]
  if (!month) return iso
  return `${Number(match[3])} ${month} ${match[1]}`
}

export function formatDateTime(iso: string): string {
  if (!iso) return ''
  // Backend stores UTC timestamps; SQLite strips timezone offsets on read.
  // Treat naive ISO datetimes as UTC and convert to the viewer's local timezone.
  const hasTime = /T\d{2}:\d{2}|\s\d{2}:\d{2}/.test(iso)
  if (!hasTime) return formatDate(iso)
  let normalized = iso.trim().replace(' ', 'T')
  if (!/(Z|[+-]\d{2}:?\d{2})$/i.test(normalized)) {
    normalized += 'Z'
  }
  const dt = new Date(normalized)
  if (Number.isNaN(dt.getTime())) {
    const date = formatDate(iso)
    const match = /T(\d{2}):(\d{2})/.exec(iso)
    return match ? `${date} ${match[1]}:${match[2]}` : date
  }
  const day = dt.getDate()
  const month = MONTHS[dt.getMonth()]
  const year = dt.getFullYear()
  const hours = String(dt.getHours()).padStart(2, '0')
  const minutes = String(dt.getMinutes()).padStart(2, '0')
  return `${day} ${month} ${year} ${hours}:${minutes}`
}

export function todayIsoDate(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

/** Probability in 0–1 shown as `87.1%`. */
export function formatProb(probability: number): string {
  return `${(probability * 100).toFixed(1)}%`
}

/** Value that is already in percent points, e.g. KFRE `risk_5yr_pct`. */
export function formatPercentPoints(percent: number): string {
  const digits = Math.abs(percent) >= 10 ? 1 : 2
  return `${percent.toFixed(digits)}%`
}

export function formatEgfr(value: number): string {
  return value.toFixed(1)
}

export function formatSlope(value: number): string {
  const signed = value > 0 ? `+${value.toFixed(2)}` : value.toFixed(2)
  return `${signed} mL/min/1.73m²/yr`
}

export function formatNumber(value: number, digits = 1): string {
  return value.toFixed(digits)
}

export function formatFeatureValue(value: number | string): string {
  if (typeof value === 'string') return value
  if (!Number.isFinite(value)) return '—'
  if (Number.isInteger(value)) return String(value)
  return value.toFixed(2)
}

export function humanizeKey(key: string): string {
  const known = METRIC_LABELS[key]
  if (known) return known
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function formatSex(sex: string): string {
  if (sex === 'F') return 'Female'
  if (sex === 'M') return 'Male'
  return sex
}

/** Rates stored as 0–1 become percents; values already above 1 are left as percents. */
export function formatRate(value: number): string {
  const percent = Math.abs(value) <= 1 ? value * 100 : value
  return `${percent.toFixed(1)}%`
}
