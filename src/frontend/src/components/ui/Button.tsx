import { Loader2 } from 'lucide-react'
import type { ButtonHTMLAttributes } from 'react'
import { cn } from './cn'

export type ButtonVariant = 'primary' | 'outline' | 'dangerOutline' | 'ghost'

export function buttonClass(variant: ButtonVariant = 'primary', className?: string): string {
  return cn(
    'relative inline-flex h-9 items-center justify-center gap-2 rounded-control px-3.5 text-[14px] font-semibold transition-colors duration-150 disabled:opacity-50',
    variant === 'primary' && 'bg-navy-brand text-white hover:bg-navy-hover',
    variant === 'outline' && 'border border-line bg-card text-navy-ink hover:border-teal hover:text-teal-text',
    variant === 'dangerOutline' &&
      'border border-line bg-card text-slate hover:border-crimson/50 hover:bg-crimson-tint hover:text-crimson',
    variant === 'ghost' && 'text-slate hover:bg-well hover:text-navy-ink',
    className,
  )
}

export function Button({
  variant = 'primary',
  loading = false,
  disabled,
  className,
  type = 'button',
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
  loading?: boolean
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={buttonClass(variant, className)}
      {...props}
    >
      {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : null}
      {children}
    </button>
  )
}
