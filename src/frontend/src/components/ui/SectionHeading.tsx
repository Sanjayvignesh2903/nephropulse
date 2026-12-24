import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

export function SectionHeading({
  title,
  subtitle,
  right,
}: {
  icon?: LucideIcon
  title: string
  subtitle?: string
  right?: ReactNode
}) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-2">
      <div>
        <h2 className="font-sans text-[12px] font-semibold uppercase tracking-wide text-slate">
          {title}
        </h2>
        {subtitle ? <p className="mt-0.5 text-[14px] font-normal text-body">{subtitle}</p> : null}
      </div>
      {right}
    </div>
  )
}
