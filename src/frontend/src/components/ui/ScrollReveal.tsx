import { useEffect, useRef, useState, type ReactNode } from 'react'
import { cn } from './cn'

/**
 * Subtle scroll-linked entrance animation.
 * Elements gently rise and fade into view as the user scrolls down.
 * Respects prefers-reduced-motion.
 */
export function ScrollReveal({
  children,
  className,
  delayMs = 0,
}: {
  children: ReactNode
  className?: string
  delayMs?: number
}) {
  const ref = useRef<HTMLDivElement>(null)
  const [visible, setVisible] = useState(true)

  useEffect(() => {
    const prefersReduced =
      typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (prefersReduced) {
      setVisible(true)
      return
    }
    const el = ref.current
    if (!el) return

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            setVisible(true)
          }
        }
      },
      { threshold: 0, rootMargin: '0px 0px -16px 0px' },
    )

    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  return (
    <div
      ref={ref}
      style={{
        transitionDelay: visible ? `${delayMs}ms` : '0ms',
        transitionTimingFunction: 'cubic-bezier(0.22, 1, 0.36, 1)',
        transitionDuration: '320ms',
      }}
      className={cn(
        'transition-[opacity,transform]',
        visible ? 'translate-y-0 opacity-100' : 'translate-y-[10px] opacity-0',
        className,
      )}
    >
      {children}
    </div>
  )
}
