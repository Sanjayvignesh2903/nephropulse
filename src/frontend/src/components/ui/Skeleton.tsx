import { cn } from './cn'

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('np-skeleton rounded-card border border-well-line/60', className)} />
}
