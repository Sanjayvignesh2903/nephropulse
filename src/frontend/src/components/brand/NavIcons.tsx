/** Bespoke inline SVG navigation icons for the NephroPulse curved rail. */

export function OverviewStackIcon({ active }: { active: boolean }) {
  return (
    <svg viewBox="0 0 28 28" className="h-6 w-6 shrink-0" fill="none" aria-hidden>
      <rect
        x="2"
        y="2"
        width="24"
        height="24"
        rx="7"
        fill={active ? 'rgba(5, 38, 89, 0.14)' : 'rgba(193, 232, 255, 0.14)'}
        stroke={active ? '#052659' : 'rgba(193, 232, 255, 0.4)'}
        strokeWidth="1"
      />
      {/* 3D-layered stacked frosted cards fanning right-to-left */}
      <rect x="13.5" y="7" width="8.5" height="14" rx="2" fill={active ? '#7DA0CA' : '#7DA0CA'} opacity="0.72" />
      <rect x="9.8" y="8.2" width="8.5" height="12.8" rx="2" fill={active ? '#5483B3' : '#C1E8FF'} opacity="0.86" />
      <rect
        x="6"
        y="9.5"
        width="8.8"
        height="11.5"
        rx="2"
        fill={active ? '#052659' : '#EEF4FB'}
        stroke={active ? '#EEF4FB' : '#5483B3'}
        strokeWidth="0.6"
      />
      <line x1="8" y1="13" x2="12.8" y2="13" stroke={active ? '#C1E8FF' : '#052659'} strokeWidth="1.2" strokeLinecap="round" />
      <line x1="8" y1="16" x2="11.5" y2="16" stroke={active ? '#C1E8FF' : '#5483B3'} strokeWidth="1.2" strokeLinecap="round" />
    </svg>
  )
}

export function WorkbenchFolderIcon({ active }: { active: boolean }) {
  return (
    <svg viewBox="0 0 28 28" className="h-6 w-6 shrink-0" fill="none" aria-hidden>
      {/* Back folder tab */}
      <path
        d="M3.5 9.5 C3.5 8.1, 4.6 7, 6 7 H10.5 L12.3 9 H22 C23.4 9, 24.5 10.1, 24.5 11.5 V20.5 C24.5 21.9, 23.4 23, 22 23 H6 C4.6 23, 3.5 21.9, 3.5 20.5 Z"
        fill={active ? '#5483B3' : 'rgba(125, 160, 202, 0.55)'}
      />
      {/* Three crisp staggered white patient record sheets peeking out */}
      <rect x="6.5" y="5.5" width="12.5" height="9" rx="1.2" fill="#FFFFFF" opacity="0.72" />
      <rect x="8.2" y="6.8" width="12.5" height="9" rx="1.2" fill="#FFFFFF" opacity="0.88" />
      <rect x="6.2" y="8.2" width="14.2" height="8" rx="1.2" fill="#FFFFFF" />
      <line x1="8.2" y1="10.4" x2="17.8" y2="10.4" stroke="#5483B3" strokeWidth="1" strokeLinecap="round" />
      {/* Front translucent frosted glass folder flap */}
      <rect
        x="3.5"
        y="11.5"
        width="21"
        height="11.5"
        rx="2.6"
        fill={active ? 'rgba(5, 38, 89, 0.88)' : 'rgba(193, 232, 255, 0.84)'}
        stroke={active ? '#C1E8FF' : '#FFFFFF'}
        strokeWidth="0.9"
      />
      <line x1="7" y1="17" x2="15" y2="17" stroke={active ? '#C1E8FF' : '#052659'} strokeWidth="1.2" strokeLinecap="round" opacity="0.75" />
    </svg>
  )
}

export function BenchmarkBarsIcon({ active }: { active: boolean }) {
  return (
    <svg viewBox="0 0 28 28" className="h-6 w-6 shrink-0" fill="none" aria-hidden>
      <rect
        x="2"
        y="2"
        width="24"
        height="24"
        rx="7"
        fill={active ? 'rgba(5, 38, 89, 0.14)' : 'rgba(193, 232, 255, 0.14)'}
        stroke={active ? '#052659' : 'rgba(193, 232, 255, 0.4)'}
        strokeWidth="1"
      />
      {/* Three stepped descending rounded vertical bars (tallest left -> medium -> shortest right) */}
      <rect x="6.2" y="7" width="4.4" height="14.2" rx="2.2" fill={active ? '#052659' : '#C1E8FF'} />
      <rect x="11.8" y="10.8" width="4.4" height="10.4" rx="2.2" fill={active ? '#5483B3' : '#7DA0CA'} />
      <rect x="17.4" y="14.4" width="4.4" height="6.8" rx="2.2" fill={active ? '#7DA0CA' : '#5483B3'} />
    </svg>
  )
}
