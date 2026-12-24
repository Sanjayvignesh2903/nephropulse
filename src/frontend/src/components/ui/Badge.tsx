import type { ActionStatus, RiskTier } from '../../api/types'
import { cn } from './cn'

function Tag({ label, className }: { label: string; className: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[12px] font-semibold leading-4',
        className,
      )}
    >
      {label}
    </span>
  )
}

export function RiskBadge({ tier }: { tier: RiskTier }) {
  if (tier === 'CRITICAL') {
    return <Tag label="CRITICAL" className="border-crimson-border bg-crimson-tint text-crimson" />
  }
  if (tier === 'HIGH' || tier === 'MEDIUM' || tier === 'MODERATE') {
    return <Tag label={tier} className="border-amber-border bg-amber-tint text-amber" />
  }
  return <Tag label={tier} className="border-line bg-well text-slate" />
}

export function StatusBadge({ status }: { status: ActionStatus }) {
  if (status === 'PENDING_REVIEW') {
    return <Tag label="PENDING" className="border-amber-border bg-amber-tint text-amber" />
  }
  if (status === 'APPROVED') {
    return <Tag label="APPROVED" className="border-teal/30 bg-emerald-tint text-teal-text" />
  }
  if (status === 'OVERRIDDEN') {
    return <Tag label="OVERRIDDEN" className="border-line bg-chip-bg text-navy-brand" />
  }
  return <Tag label="REJECTED" className="border-line bg-well text-slate" />
}

export function PriorityBadge({ priority }: { priority: string }) {
  if (priority === 'CRITICAL') {
    return <Tag label="CRITICAL" className="border-crimson-border bg-crimson-tint text-crimson" />
  }
  if (priority === 'HIGH' || priority === 'MODERATE') {
    return <Tag label={priority} className="border-amber-border bg-amber-tint text-amber" />
  }
  return <Tag label={priority} className="border-line bg-well text-slate" />
}
