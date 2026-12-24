import { useEffect, useState } from 'react'
import { api, ApiError } from '../../api/client'
import type { LabEvent, WorklistItem } from '../../api/types'
import { useOnline } from '../../context/ConnectivityContext'
import { formatNumber, todayIsoDate } from '../../lib/format'
import { Button } from '../ui/Button'
import { Modal } from '../ui/Modal'

interface Draft {
  measurement_date: string
  serum_creatinine: string
  uacr: string
  systolic_bp: string
  diastolic_bp: string
  hba1c: string
  potassium: string
}

function fromLatest(lab: LabEvent | undefined): Draft {
  return {
    measurement_date: todayIsoDate(),
    serum_creatinine: lab ? formatNumber(lab.serum_creatinine, 2) : '',
    uacr: lab?.uacr === null || lab?.uacr === undefined ? '' : formatNumber(lab.uacr, 1),
    systolic_bp: lab?.systolic_bp === null || lab?.systolic_bp === undefined ? '125' : String(Math.round(lab.systolic_bp)),
    diastolic_bp: lab?.diastolic_bp === null || lab?.diastolic_bp === undefined ? '80' : String(Math.round(lab.diastolic_bp)),
    hba1c: lab?.hba1c === null || lab?.hba1c === undefined ? '5.8' : formatNumber(lab.hba1c, 1),
    potassium: lab?.potassium === null || lab?.potassium === undefined ? '' : formatNumber(lab.potassium, 1),
  }
}

function parseNumber(value: string): number | null {
  if (value.trim() === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

export function LabIngestModal({
  open,
  patientId,
  latest,
  onClose,
  onScored,
}: {
  open: boolean
  patientId: string
  latest: LabEvent | undefined
  onClose: () => void
  onScored: (item: WorklistItem) => void
}) {
  const online = useOnline()
  const [draft, setDraft] = useState<Draft>(() => fromLatest(latest))
  const [error, setError] = useState('')
  const [streaming, setStreaming] = useState(false)

  useEffect(() => {
    if (open) {
      setDraft(fromLatest(latest))
      setError('')
    }
  }, [open, patientId, latest])

  const set = (key: keyof Draft, value: string) => setDraft((current) => ({ ...current, [key]: value }))

  const submit = async () => {
    setError('')
    const scr = parseNumber(draft.serum_creatinine)
    const uacr = parseNumber(draft.uacr)
    const sbp = parseNumber(draft.systolic_bp)
    const dbp = parseNumber(draft.diastolic_bp)
    const hba1c = parseNumber(draft.hba1c)
    const potassium = parseNumber(draft.potassium)
    if (!draft.measurement_date) return setError('Choose a measurement date.')
    if (scr === null || scr <= 0 || scr > 25) return setError('Serum creatinine must be between 0 and 25.')
    if (uacr === null || uacr < 0 || uacr > 20000) return setError('UACR is required (0–20000).')
    if (sbp === null || sbp < 70 || sbp > 260) return setError('Systolic BP must be 70–260.')
    if (dbp === null || dbp < 40 || dbp > 160) return setError('Diastolic BP must be 40–160.')
    if (hba1c === null || hba1c < 3.5 || hba1c > 20) return setError('HbA1c must be 3.5–20.')
    if (potassium !== null && (potassium < 2 || potassium > 9)) return setError('Potassium must be 2–9, or left blank.')
    setStreaming(true)
    try {
      const item = await api.ingestLab({
        patient_id: patientId,
        measurement_date: draft.measurement_date,
        serum_creatinine: scr,
        uacr,
        systolic_bp: Math.round(sbp),
        diastolic_bp: Math.round(dbp),
        hba1c,
        ...(potassium === null ? {} : { potassium }),
      })
      onScored(item)
      onClose()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The lab event could not be scored.')
    } finally {
      setStreaming(false)
    }
  }

  return (
    <Modal open={open} title="Add New Lab Result" onClose={onClose}>
      <p className="text-sm text-slate">
        Record a new lab result for <span className="font-mono font-semibold text-navy-brand">{patientId}</span>.
      </p>
      {streaming ? (
        <p className="mt-3 rounded-card border border-line bg-well px-3 py-2 text-xs font-medium text-navy-brand">
          Updating patient trend and kidney risk score…
        </p>
      ) : null}
      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="text-xs font-medium text-navy-ink">
          Date
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 text-sm text-navy-ink"
            type="date"
            value={draft.measurement_date}
            onChange={(event) => set('measurement_date', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Serum creatinine
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.serum_creatinine}
            onChange={(event) => set('serum_creatinine', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          UACR
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.uacr}
            onChange={(event) => set('uacr', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Potassium (optional)
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.potassium}
            onChange={(event) => set('potassium', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Systolic BP
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.systolic_bp}
            onChange={(event) => set('systolic_bp', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Diastolic BP
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.diastolic_bp}
            onChange={(event) => set('diastolic_bp', event.target.value)}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink sm:col-span-2">
          HbA1c
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={draft.hba1c}
            onChange={(event) => set('hba1c', event.target.value)}
          />
        </label>
      </div>
      {error ? <p className="mt-3 text-xs font-medium text-crimson">{error}</p> : null}
      <div className="mt-5 flex gap-2">
        <Button loading={streaming} disabled={!online} onClick={() => void submit()}>
          {streaming ? 'Updating…' : 'Save Lab Result'}
        </Button>
        <Button variant="ghost" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </Modal>
  )
}
