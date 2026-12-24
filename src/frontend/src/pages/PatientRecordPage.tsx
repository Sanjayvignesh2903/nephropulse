import { ArrowLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { PatientCanvas, type FlashState } from '../components/patient/PatientCanvas'
import { buttonClass } from '../components/ui/Button'

export function PatientRecordPage() {
  const { patientId } = useParams<{ patientId: string }>()
  const [flash, setFlash] = useState<FlashState>({ risk: false, slope: false })

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link to="/workbench" className={buttonClass('outline', 'h-9 px-3.5 text-xs')}>
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Back to Workbench
        </Link>
        <Link to="/approvals" className="text-xs font-semibold text-navy-brand hover:underline">
          Open Care Review Queue →
        </Link>
      </div>
      <PatientCanvas
        patientId={patientId}
        flash={flash}
        onIngested={(item, before) => {
          setFlash({
            risk: item.xgb_risk_prob !== before.risk,
            slope: item.egfr_slope !== before.slope,
          })
          window.setTimeout(() => setFlash({ risk: false, slope: false }), 1800)
        }}
      />
    </div>
  )
}
