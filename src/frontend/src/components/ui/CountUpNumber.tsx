import { useEffect, useRef, useState } from 'react'

export function CountUpNumber({
  value,
  decimals = 0,
  suffix = '',
  durationMs = 800,
}: {
  value: number
  decimals?: number
  suffix?: string
  durationMs?: number
}) {
  const ref = useRef<HTMLSpanElement>(null)
  const [display, setDisplay] = useState<number>(0)
  const hasAnimated = useRef(false)

  useEffect(() => {
    const prefersReduced =
      typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

    if (prefersReduced) {
      setDisplay(value)
      hasAnimated.current = true
      return
    }

    if (hasAnimated.current) {
      setDisplay(value)
      return
    }

    const el = ref.current
    if (!el) return

    let frame = 0
    const startAnimation = () => {
      hasAnimated.current = true
      const startTime = performance.now()
      const step = (now: number) => {
        const elapsed = now - startTime
        const progress = Math.min(1, elapsed / durationMs)
        const eased = 1 - Math.pow(1 - progress, 3)
        setDisplay(value * eased)
        if (progress < 1) {
          frame = requestAnimationFrame(step)
        } else {
          setDisplay(value)
        }
      }
      frame = requestAnimationFrame(step)
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          observer.disconnect()
          startAnimation()
        }
      },
      { threshold: 0.1 },
    )

    observer.observe(el)
    return () => {
      observer.disconnect()
      if (frame) cancelAnimationFrame(frame)
    }
  }, [value, durationMs])

  return (
    <span ref={ref} className="tabular-nums">
      {display.toFixed(decimals)}
      {suffix}
    </span>
  )
}
