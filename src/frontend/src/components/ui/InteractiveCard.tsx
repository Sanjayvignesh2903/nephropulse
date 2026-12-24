import { ArrowUpRight } from 'lucide-react'
import type { HTMLAttributes, MouseEvent, ReactNode } from 'react'
import { cn } from './cn'

export type InteractiveCardVariant = 'elevated' | 'clickable' | 'static'

export interface InteractiveCardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: InteractiveCardVariant
  showArrow?: boolean
  children: ReactNode
}

export function InteractiveCard({
  variant = 'static',
  showArrow = true,
  className,
  children,
  onClick,
  role,
  tabIndex,
  ...props
}: InteractiveCardProps) {
  const isClickable = variant === 'clickable' || Boolean(onClick)
  const variantClass = isClickable ? 'np-card-clickable group' : 'np-card-static'

  return (
    <div
      role={role ?? (onClick ? 'button' : undefined)}
      tabIndex={tabIndex ?? (onClick ? 0 : undefined)}
      onClick={onClick}
      onKeyDown={(event) => {
        if (onClick && (event.key === 'Enter' || event.key === ' ')) {
          event.preventDefault()
          onClick(event as unknown as MouseEvent<HTMLDivElement>)
        }
        props.onKeyDown?.(event)
      }}
      className={cn('np-interactive-card rounded-card', variantClass, className)}
      {...props}
    >
      {isClickable && showArrow ? (
        <span
          aria-hidden
          className="pointer-events-none absolute right-3 top-3 z-20 flex h-5 w-5 items-center justify-center rounded-control text-teal-text opacity-0 transition-opacity duration-150 group-hover:opacity-100"
        >
          <ArrowUpRight className="h-3.5 w-3.5" />
        </span>
      ) : null}
      {children}
    </div>
  )
}
