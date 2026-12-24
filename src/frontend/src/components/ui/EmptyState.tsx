import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

export function EmptyState({
  icon: Icon,
  title,
  hint,
  action,
}: {
  icon: LucideIcon
  title: string
  hint: string
  action?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-card border border-line bg-card px-6 py-12 text-center shadow-card">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-chip-bg text-navy-brand">
        <Icon className="h-5 w-5" aria-hidden />
      </div>
      <h2 className="mt-4 text-base font-semibold text-navy-ink">{title}</h2>
      <p className="mt-1.5 max-w-md text-sm text-slate">{hint}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  )
}
