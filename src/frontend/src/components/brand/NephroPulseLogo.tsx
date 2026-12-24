import { cn } from '../ui/cn'

export function NephroPulseLogo({
  iconOnly = false,
  size = 'md',
  showSubtitle = false,
  inverted = false,
  className,
}: {
  iconOnly?: boolean
  size?: 'sm' | 'md' | 'lg'
  showSubtitle?: boolean
  inverted?: boolean
  className?: string
}) {
  const iconDim = size === 'sm' ? 'h-9 w-9' : size === 'lg' ? 'h-11 w-11' : 'h-[38px] w-[38px]'

  return (
    <div className={cn('flex items-center gap-3', className)}>
      {/* Official NephroPulse Squircle Icon (twin bean-shaped kidneys + ECG wave + #E11D48 peak dot) */}
      <span
        className={cn(
          iconDim,
          'flex shrink-0 items-center justify-center rounded-[12px] bg-navy-brand shadow-card',
          inverted ? 'border border-ice-blue/30 bg-navy-ink' : '',
        )}
      >
        <svg viewBox="0 0 64 64" className="h-[80%] w-[80%]" fill="none" aria-hidden>
          {/* Left Kidney */}
          <path
            d="M23.5 17.5 C16.5 17.5, 11.5 23.8, 11.5 32 C11.5 40.2, 16.5 46.5, 23.5 46.5 C27.2 46.5, 29.2 43.2, 27.6 39.2 C26.6 36.8, 25.0 34.8, 25.0 32 C25.0 29.2, 26.6 27.2, 27.6 24.8 C29.2 20.8, 27.2 17.5, 23.5 17.5 Z"
            stroke="#FFFFFF"
            strokeWidth="2.8"
            strokeLinejoin="round"
          />
          <path
            d="M17.2 25.2 C15.4 27.4, 15.0 29.7, 15.0 32"
            stroke="#C1E8FF"
            strokeWidth="2.4"
            strokeLinecap="round"
          />

          {/* Right Kidney */}
          <path
            d="M40.5 17.5 C47.5 17.5, 52.5 23.8, 52.5 32 C52.5 40.2, 47.5 46.5, 40.5 46.5 C36.8 46.5, 34.8 43.2, 36.4 39.2 C37.4 36.8, 39.0 34.8, 39.0 32 C39.0 29.2, 37.4 27.2, 36.4 24.8 C34.8 20.8, 36.8 17.5, 40.5 17.5 Z"
            stroke="#FFFFFF"
            strokeWidth="2.8"
            strokeLinejoin="round"
          />
          <path
            d="M46.8 25.2 C48.6 27.4, 49.0 29.7, 49.0 32"
            stroke="#C1E8FF"
            strokeWidth="2.4"
            strokeLinecap="round"
          />

          {/* ECG Pulse Waveform bridging both kidneys */}
          <path
            d="M23.5 32 H28.8 L31.2 26.4 L33.8 36.8 L36.4 30.8 C37.2 29.0, 39.0 29.2, 40.5 32"
            stroke="#C1E8FF"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Bright Coral-Crimson Early-Warning Node right above peak */}
          <circle cx="31.2" cy="21.5" r="2.2" fill="#E11D48" />
        </svg>
      </span>

      {!iconOnly ? (
        <div className="min-w-0 leading-tight">
          <div className="flex items-baseline whitespace-nowrap text-[19px] tracking-[-0.02em]">
            <span className={cn('font-display font-bold', inverted ? 'text-white' : 'text-navy-ink')}>
              Nephro
            </span>
            <span className={cn('font-sans font-medium', inverted ? 'text-ice-blue' : 'text-steel-blue')}>
              Pulse
            </span>
          </div>
          {showSubtitle ? (
            <p className={cn('truncate text-[12px] font-medium', inverted ? 'text-ice-blue/80' : 'text-slate')}>
              Early Kidney Care · Clinical Monitoring
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
