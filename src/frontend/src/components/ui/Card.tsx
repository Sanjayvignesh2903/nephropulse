import type { ReactNode } from 'react'
import { InteractiveCard, type InteractiveCardProps } from './InteractiveCard'
import { cn } from './cn'

export function Card({
  className,
  variant = 'static',
  children,
  ...props
}: InteractiveCardProps) {
  return (
    <InteractiveCard variant={variant} className={cn('flex flex-col overflow-hidden', className)} {...props}>
      {children}
    </InteractiveCard>
  )
}

export function CardHeader({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-4 border-b border-well-line bg-well px-6 py-4">
      <div className="min-w-0">
        <h2 className="font-sans text-[16px] font-semibold leading-6 text-navy-ink">{title}</h2>
        {hint ? <p className="mt-0.5 text-[12px] font-normal text-slate">{hint}</p> : null}
      </div>
      {action}
    </header>
  )
}
