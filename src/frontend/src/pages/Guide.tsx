import { BookOpen, HeartPulse, Keyboard, ShieldCheck, Workflow } from 'lucide-react'
import { InteractiveCard } from '../components/ui/InteractiveCard'
import { ScrollReveal } from '../components/ui/ScrollReveal'
import { SectionHeading } from '../components/ui/SectionHeading'

const CARE_STEPS = [
  {
    step: '01',
    title: 'Continuous Lab Monitoring',
    detail: 'Tracks creatinine, eGFR, urine albumin, blood pressure, HbA1c, and potassium across patient visits.',
  },
  {
    step: '02',
    title: 'Race-Free Kidney Function',
    detail: 'Uses modern eGFR equations and multi-visit slope tracking to separate true decline from single-visit noise.',
  },
  {
    step: '03',
    title: 'Early Risk Detection',
    detail: 'Highlights patients losing kidney function faster than 5 mL/min per year even while eGFR remains above 60.',
  },
  {
    step: '04',
    title: 'Medication Safety Checks',
    detail: 'Flags nephrotoxic painkillers and checks potassium levels before suggesting kidney-protective medications.',
  },
  {
    step: '05',
    title: 'Clinical Guideline Support',
    detail: 'Matches patient findings to KDIGO clinical guidance so recommendations remain easy to verify.',
  },
  {
    step: '06',
    title: 'Shared Clinician Review',
    detail: 'Nurses and Doctors review, note, approve, override, or reject every action in one shared audit record.',
  },
]

const THRESHOLDS = [
  { label: 'Standard Alert Cutoff', value: 'eGFR < 60', note: 'Traditional clinic trigger' },
  { label: 'Rapid Decline Rate', value: '< -5.0 /yr', note: 'Annual eGFR drop alert' },
  { label: 'Potassium Safety Limit', value: 'K+ >= 5.2', note: 'Holds ACEi/ARB initiation' },
  { label: 'Acute Creatinine Jump', value: '+0.30 mg/dL', note: 'Flags possible acute injury' },
]

export function Guide() {
  return (
    <div className="flex flex-col gap-10">
      <ScrollReveal>
        <section>
          <SectionHeading
            icon={Workflow}
            title="Clinical Care Workflow"
            subtitle="Plain-language overview of how NephroPulse supports patient monitoring"
          />
          <div className="np-dim-group grid grid-cols-1 items-stretch gap-6 md:grid-cols-2 lg:grid-cols-3">
            {CARE_STEPS.map((item) => (
              <InteractiveCard key={item.step} variant="elevated" className="flex h-full flex-col justify-between p-6">
                <div>
                  <span className="font-mono text-xs font-semibold text-steel-blue">STEP {item.step}</span>
                  <h3 className="mt-1.5 font-display text-[19px] font-bold text-navy-ink">{item.title}</h3>
                  <p className="mt-2.5 text-[15px] leading-relaxed text-body">{item.detail}</p>
                </div>
              </InteractiveCard>
            ))}
          </div>
        </section>
      </ScrollReveal>

      <ScrollReveal>
        <section>
          <SectionHeading
            icon={ShieldCheck}
            title="Clinical Reference Values"
            subtitle="Key kidney thresholds highlighted across charts and reviews"
          />
          <div className="grid grid-cols-1 items-stretch gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {THRESHOLDS.map((item) => (
              <InteractiveCard key={item.label} variant="static" className="flex h-full flex-col justify-between p-6">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate">{item.label}</p>
                <p className="mt-2 font-mono text-2xl font-bold tabular-nums text-navy-ink">{item.value}</p>
                <p className="mt-1.5 text-[13px] text-body">{item.note}</p>
              </InteractiveCard>
            ))}
          </div>
        </section>
      </ScrollReveal>

      <ScrollReveal>
        <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-2">
          <InteractiveCard variant="static" className="p-6">
            <div className="flex items-center gap-2.5 text-navy-ink">
              <Keyboard className="h-5 w-5 text-navy-brand" aria-hidden />
              <h2 className="font-display text-[20px] font-bold">Quick Shortcuts</h2>
            </div>
            <ul className="mt-4 space-y-3 text-[15px] text-body">
              <li className="flex items-center justify-between gap-3 border-b border-well-line pb-2.5">
                <span>Search patients or jump pages</span>
                <kbd className="np-well rounded-lg px-2 py-0.5 font-mono text-xs font-semibold text-navy-brand">
                  Ctrl + K
                </kbd>
              </li>
              <li className="flex items-center justify-between gap-3 border-b border-well-line pb-2.5">
                <span>Download patient summary PDF</span>
                <span className="font-mono text-xs text-slate">Top bar · Download Report</span>
              </li>
              <li className="flex items-center justify-between gap-3">
                <span>Switch Nurse or Doctor account</span>
                <span className="font-mono text-xs text-slate">Top bar · Sign Out</span>
              </li>
            </ul>
          </InteractiveCard>

          <InteractiveCard variant="static" className="p-6">
            <div className="flex items-center gap-2.5 text-navy-ink">
              <HeartPulse className="h-5 w-5 text-navy-brand" aria-hidden />
              <h2 className="font-display text-[20px] font-bold">Acknowledgements</h2>
            </div>
            <div className="mt-4 space-y-2.5 text-[15px] leading-relaxed text-body">
              <p>
                <strong className="text-navy-ink">NephroPulse</strong> supports early chronic kidney disease monitoring
                and collaborative Nurse/Doctor care reviews.
              </p>
              <p className="text-[13px] text-slate">
                Informed by published KDIGO clinical practice standards and race-free eGFR estimation guidelines.
              </p>
              <p className="flex items-center gap-1.5 pt-1 text-xs font-medium text-navy-brand">
                <BookOpen className="h-4 w-4" aria-hidden />
                Designed for clinical decision support — final care decisions remain with licensed clinicians.
              </p>
            </div>
          </InteractiveCard>
        </div>
      </ScrollReveal>
    </div>
  )
}
