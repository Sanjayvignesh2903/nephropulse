import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../../api/client'
import type { NewPatientBody } from '../../api/types'
import { useOnline } from '../../context/ConnectivityContext'
import { useToast } from '../../context/ToastContext'
import { Button } from '../ui/Button'
import { Modal } from '../ui/Modal'

interface LabDraft {
  measurement_date: string
  serum_creatinine: string
  uacr: string
  systolic_bp: string
  diastolic_bp: string
  hba1c: string
  potassium: string
}

interface FormState {
  patient_id: string
  patient_name: string
  allergies: string
  age: string
  is_female: boolean
  bmi: string
  has_diabetes: boolean
  has_hypertension: boolean
  prior_aki: boolean
  active_nsaid: boolean
  active_raas: boolean
  active_sglt2i: boolean
  labs: LabDraft[]
}

function blankLab(): LabDraft {
  return {
    measurement_date: '',
    serum_creatinine: '',
    uacr: '',
    systolic_bp: '',
    diastolic_bp: '',
    hba1c: '',
    potassium: '',
  }
}

function emptyForm(): FormState {
  return {
    patient_id: '',
    patient_name: '',
    allergies: '',
    age: '',
    is_female: true,
    bmi: '',
    has_diabetes: false,
    has_hypertension: false,
    prior_aki: false,
    active_nsaid: false,
    active_raas: false,
    active_sglt2i: false,
    labs: [blankLab(), blankLab()],
  }
}

function sampleForm(): FormState {
  return {
    patient_id: '',
    patient_name: 'Kavitha Subramanian',
    allergies: 'Sulfa Drugs',
    age: '58',
    is_female: true,
    bmi: '29.4',
    has_diabetes: true,
    has_hypertension: true,
    prior_aki: false,
    active_nsaid: true,
    active_raas: false,
    active_sglt2i: false,
    labs: [
      { measurement_date: '2023-01-15', serum_creatinine: '0.90', uacr: '40', systolic_bp: '138', diastolic_bp: '86', hba1c: '7.2', potassium: '4.4' },
      { measurement_date: '2024-01-15', serum_creatinine: '1.05', uacr: '85', systolic_bp: '142', diastolic_bp: '88', hba1c: '7.4', potassium: '4.6' },
      { measurement_date: '2025-01-15', serum_creatinine: '1.20', uacr: '140', systolic_bp: '146', diastolic_bp: '90', hba1c: '7.6', potassium: '4.8' },
    ],
  }
}

function num(value: string): number | null {
  if (value.trim() === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

function validate(form: FormState): { body: NewPatientBody } | { error: string } {
  const age = num(form.age)
  const bmi = num(form.bmi)
  if (form.patient_name.trim().length < 2) return { error: 'Enter the patient full name.' }
  if (age === null || age < 18 || age > 110) return { error: 'Age must be 18–110.' }
  if (bmi === null || bmi < 12 || bmi > 70) return { error: 'BMI must be 12–70.' }
  if (form.labs.length < 2) return { error: 'Add at least 2 lab visits. Three or more make the slope more reliable.' }
  const labs: NewPatientBody['labs'] = []
  for (let index = 0; index < form.labs.length; index += 1) {
    const lab = form.labs[index]
    if (!lab) return { error: 'A lab row is missing.' }
    const scr = num(lab.serum_creatinine)
    const uacr = num(lab.uacr)
    const sbp = num(lab.systolic_bp)
    const dbp = num(lab.diastolic_bp)
    const hba1c = num(lab.hba1c)
    const potassium = num(lab.potassium)
    const label = `Visit ${index + 1}`
    if (!lab.measurement_date) return { error: `${label}: choose a date.` }
    if (scr === null || scr <= 0 || scr > 25) return { error: `${label}: creatinine must be greater than 0 and at most 25.` }
    if (uacr === null || uacr < 0 || uacr > 20000) return { error: `${label}: UACR is required (0–20000).` }
    if (sbp === null || sbp < 70 || sbp > 260) return { error: `${label}: systolic BP must be 70–260.` }
    if (dbp === null || dbp < 40 || dbp > 160) return { error: `${label}: diastolic BP must be 40–160.` }
    if (hba1c === null || hba1c < 3.5 || hba1c > 20) return { error: `${label}: HbA1c must be 3.5–20.` }
    if (potassium !== null && (potassium < 2 || potassium > 9)) return { error: `${label}: potassium must be 2–9, or left blank.` }
    labs.push({
      measurement_date: lab.measurement_date,
      serum_creatinine: scr,
      uacr,
      systolic_bp: Math.round(sbp),
      diastolic_bp: Math.round(dbp),
      hba1c,
      potassium,
    })
  }
  const body: NewPatientBody = {
    patient_name: form.patient_name.trim(),
    allergies: form.allergies
      .split(',')
      .map((x) => x.trim())
      .filter(Boolean),
    age: Math.round(age),
    is_female: form.is_female,
    bmi,
    has_diabetes: form.has_diabetes,
    has_hypertension: form.has_hypertension,
    prior_aki: form.prior_aki,
    active_nsaid: form.active_nsaid,
    active_raas: form.active_raas,
    active_sglt2i: form.active_sglt2i,
    labs,
  }
  const id = form.patient_id.trim()
  if (id) body.patient_id = id.slice(0, 64)
  return { body }
}

export function TriagePatientModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const online = useOnline()
  const { push } = useToast()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [form, setForm] = useState<FormState>(emptyForm)
  const [error, setError] = useState('')
  const [scoring, setScoring] = useState(false)

  const patch = (partial: Partial<FormState>) => setForm((current) => ({ ...current, ...partial }))
  const patchLab = (index: number, partial: Partial<LabDraft>) => {
    setForm((current) => ({
      ...current,
      labs: current.labs.map((lab, labIndex) => (labIndex === index ? { ...lab, ...partial } : lab)),
    }))
  }

  const submit = async () => {
    const result = validate(form)
    if ('error' in result) {
      setError(result.error)
      return
    }
    setError('')
    setScoring(true)
    try {
      const created = await api.createPatient(result.body)
      await queryClient.invalidateQueries({ queryKey: ['worklist'] })
      await queryClient.invalidateQueries({ queryKey: ['metrics'] })
      push(`Patient ${created.patient_id} scored and added to the worklist.`, 'success')
      onClose()
      setForm(emptyForm())
      navigate(`/workbench/${created.patient_id}`)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Scoring failed.')
    } finally {
      setScoring(false)
    }
  }

  return (
    <Modal open={open} title="Triage New Patient" onClose={onClose} wide>
      <p className="text-sm text-slate">
        Enter patient details and at least two lab visits to calculate kidney risk score.
      </p>
      {form.labs.length < 3 ? (
        <p className="mt-1.5 text-xs font-medium text-navy-brand">
          Three or more visits improve trend accuracy.
        </p>
      ) : null}
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button
          variant="outline"
          onClick={() => {
            setForm(sampleForm())
            setError('')
          }}
        >
          Prefill example
        </Button>
        <p className="text-xs text-slate">Sample data for a practice triage. It is not a real chart until you submit.</p>
      </div>
      {scoring ? (
        <p className="mt-3 rounded-card border border-line bg-well px-3 py-2 text-xs font-medium text-navy-brand">
          Calculating kidney risk score and care recommendations…
        </p>
      ) : null}
      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="text-xs font-medium text-navy-ink sm:col-span-2">
          Patient Full Name (required)
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 text-sm text-navy-ink"
            value={form.patient_name}
            placeholder="e.g. Meenakshi Sundaram"
            required
            onChange={(event) => patch({ patient_name: event.target.value })}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Patient ID (optional)
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={form.patient_id}
            placeholder="Auto-generated if blank"
            onChange={(event) => patch({ patient_id: event.target.value })}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Allergies (comma-separated, blank = NKDA)
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 text-sm text-navy-ink"
            value={form.allergies}
            placeholder="e.g. Sulfa Drugs, Penicillin"
            onChange={(event) => patch({ allergies: event.target.value })}
          />
        </label>
        <label className="text-xs font-medium text-navy-ink">
          Age
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            inputMode="numeric"
            value={form.age}
            onChange={(event) => patch({ age: event.target.value })}
          />
        </label>
        <fieldset className="text-xs font-medium text-navy-ink">
          <legend>Sex</legend>
          <div className="mt-2 flex gap-4 text-sm text-body">
            <label className="inline-flex items-center gap-2">
              <input type="radio" name="sex" checked={form.is_female} onChange={() => patch({ is_female: true })} /> Female
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="radio" name="sex" checked={!form.is_female} onChange={() => patch({ is_female: false })} /> Male
            </label>
          </div>
        </fieldset>
        <label className="text-xs font-medium text-navy-ink">
          BMI
          <input
            className="mt-1 h-10 w-full rounded-card border border-line bg-well px-3 font-mono text-sm text-navy-ink"
            value={form.bmi}
            onChange={(event) => patch({ bmi: event.target.value })}
          />
        </label>
      </div>
      <div className="mt-4 flex flex-wrap gap-4 text-sm text-body">
        {(
          [
            ['has_diabetes', 'Diabetes'],
            ['has_hypertension', 'Hypertension'],
            ['prior_aki', 'Prior AKI'],
            ['active_nsaid', 'Active NSAID'],
            ['active_raas', 'Active RAAS'],
            ['active_sglt2i', 'Active SGLT2i'],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="inline-flex items-center gap-2">
            <input type="checkbox" checked={form[key]} onChange={(event) => patch({ [key]: event.target.checked })} />
            {label}
          </label>
        ))}
      </div>
      <div className="mt-4 overflow-x-auto rounded-card border border-line">
        <table className="w-full min-w-[720px] text-left text-xs text-navy-ink">
          <thead className="bg-well text-navy-ink">
            <tr>
              {['Date', 'Scr', 'UACR', 'SBP', 'DBP', 'HbA1c', 'K+ (optional)', ''].map((heading) => (
                <th key={heading || 'remove'} className="px-2 py-2.5 font-semibold">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-well-line">
            {form.labs.map((lab, index) => (
              <tr key={index}>
                <td className="px-2 py-1.5">
                  <input
                    aria-label={`Visit ${index + 1} date`}
                    type="date"
                    className="h-9 w-full rounded-card border border-line bg-well px-2 text-xs text-navy-ink"
                    value={lab.measurement_date}
                    onChange={(event) => patchLab(index, { measurement_date: event.target.value })}
                  />
                </td>
                {(['serum_creatinine', 'uacr', 'systolic_bp', 'diastolic_bp', 'hba1c', 'potassium'] as const).map(
                  (field) => (
                    <td key={field} className="px-2 py-1.5">
                      <input
                        aria-label={`Visit ${index + 1} ${field}`}
                        className="h-9 w-full rounded-card border border-line bg-well px-2 font-mono text-xs text-navy-ink"
                        value={lab[field]}
                        onChange={(event) => patchLab(index, { [field]: event.target.value })}
                      />
                    </td>
                  ),
                )}
                <td className="px-2 py-1.5">
                  <button
                    type="button"
                    className="h-9 px-2 text-xs font-medium text-crimson disabled:opacity-40"
                    aria-label={`Remove visit ${index + 1}`}
                    disabled={form.labs.length <= 1}
                    onClick={() => patch({ labs: form.labs.filter((_, labIndex) => labIndex !== index) })}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Button variant="outline" className="mt-3" onClick={() => patch({ labs: [...form.labs, blankLab()] })}>
        Add visit
      </Button>
      {error ? <p className="mt-3 text-xs font-medium text-crimson">{error}</p> : null}
      <div className="mt-4">
        <Button loading={scoring} disabled={!online} onClick={() => void submit()}>
          {scoring ? 'Scoring…' : 'Score and add to worklist'}
        </Button>
      </div>
    </Modal>
  )
}
