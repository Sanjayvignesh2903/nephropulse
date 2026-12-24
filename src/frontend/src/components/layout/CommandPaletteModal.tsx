import {
  Activity,
  ArrowRight,
  BarChart3,
  ClipboardCheck,
  Clock,
  FlaskConical,
  LayoutDashboard,
  Search,
  UserPlus,
  X,
} from 'lucide-react'
import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { useWorklistQuery } from '../../api/queries'
import { formatEgfr, formatProb } from '../../lib/format'
import { usePatientLists } from '../../lib/patientLists'
import { RiskBadge } from '../ui/Badge'
import { cn } from '../ui/cn'

interface PaletteItem {
  id: string
  group: 'Recent' | 'Patients' | 'Actions' | 'Pages'
  title: string
  subtitle?: string
  badge?: ReactNode
  run: () => void
}

export function CommandPaletteModal({
  open,
  onClose,
  onOpenTriage,
  currentPatientId,
}: {
  open: boolean
  onClose: () => void
  onOpenTriage: () => void
  currentPatientId?: string
}) {
  const navigate = useNavigate()
  const worklistQuery = useWorklistQuery(false)
  const { recent } = usePatientLists()
  const [query, setQuery] = useState('')
  const [activeIdx, setActiveIdx] = useState(0)

  useEffect(() => {
    if (open) {
      setQuery('')
      setActiveIdx(0)
    }
  }, [open])

  const items = useMemo<PaletteItem[]>(() => {
    const q = query.trim().toLowerCase()
    const worklist = worklistQuery.data ?? []
    const byId = new Map(worklist.map((w) => [w.patient_id, w]))

    const pages: PaletteItem[] = [
      {
        id: 'page-overview',
        group: 'Pages',
        title: 'Clinical Overview',
        subtitle: 'Active patient counts, early decline, and pending reviews',
        badge: <LayoutDashboard className="h-4 w-4 text-steel-blue" aria-hidden />,
        run: () => navigate('/'),
      },
      {
        id: 'page-workbench',
        group: 'Pages',
        title: 'Patient Workbench',
        subtitle: 'Ranked risk list, trends, risk factors & care actions',
        badge: <Activity className="h-4 w-4 text-steel-blue" aria-hidden />,
        run: () => navigate('/workbench'),
      },
      {
        id: 'page-approvals',
        group: 'Pages',
        title: 'Care Reviews & Audit Log',
        subtitle: 'Pending Nurse/Doctor reviews and permanent history',
        badge: <ClipboardCheck className="h-4 w-4 text-steel-blue" aria-hidden />,
        run: () => navigate('/approvals'),
      },
      {
        id: 'page-benchmark',
        group: 'Pages',
        title: 'Risk Accuracy',
        subtitle: 'Longitudinal Risk vs. Standard KFRE comparison',
        badge: <BarChart3 className="h-4 w-4 text-steel-blue" aria-hidden />,
        run: () => navigate('/benchmark'),
      },
    ]

    const actions: PaletteItem[] = [
      {
        id: 'act-triage',
        group: 'Actions',
        title: 'Triage New Patient',
        subtitle: 'Enter patient labs and calculate kidney risk score',
        badge: <UserPlus className="h-4 w-4 text-navy-brand" aria-hidden />,
        run: () => onOpenTriage(),
      },
      ...(currentPatientId
        ? [
            {
              id: 'act-sim-lab',
              group: 'Actions' as const,
              title: `Add New Lab Result (${currentPatientId})`,
              subtitle: 'Record a new lab measurement on the active chart',
              badge: <FlaskConical className="h-4 w-4 text-navy-brand" aria-hidden />,
              run: () => {
                navigate(`/workbench/${currentPatientId}`)
                window.dispatchEvent(new CustomEvent('nephropulse:open-lab-ingest'))
              },
            },
          ]
        : []),
    ]

    const recentItems: PaletteItem[] = recent
      .map((pid) => byId.get(pid))
      .filter((w): w is NonNullable<typeof w> => Boolean(w))
      .map((w) => ({
        id: `recent-${w.patient_id}`,
        group: 'Recent' as const,
        title: w.patient_name || w.patient_id,
        subtitle: `${w.patient_id} · ${w.age}${w.sex} · ${w.kdigo_g_stage}/${w.kdigo_a_stage} · eGFR ${formatEgfr(w.latest_egfr)} · ${formatProb(w.xgb_risk_prob)}`,
        badge: <Clock className="h-4 w-4 text-slate-blue" aria-hidden />,
        run: () => navigate(`/workbench/${w.patient_id}`),
      }))

    if (!q) {
      return [...recentItems, ...actions, ...pages]
    }

    const matchingPatients: PaletteItem[] = worklist
      .filter(
        (w) =>
          w.patient_id.toLowerCase().includes(q) ||
          (w.patient_name ?? '').toLowerCase().includes(q) ||
          w.risk_tier.toLowerCase().includes(q) ||
          w.kdigo_g_stage.toLowerCase().includes(q),
      )
      .slice(0, 10)
      .map((w) => ({
        id: `pt-${w.patient_id}`,
        group: 'Patients' as const,
        title: w.patient_name || w.patient_id,
        subtitle: `${w.patient_id} · ${w.age}${w.sex} · eGFR ${formatEgfr(w.latest_egfr)} · slope ${w.egfr_slope.toFixed(1)}/yr · ${formatProb(w.xgb_risk_prob)}`,
        badge: <RiskBadge tier={w.risk_tier} />,
        run: () => navigate(`/workbench/${w.patient_id}`),
      }))

    const matchingCommands = [...actions, ...pages].filter(
      (i) => i.title.toLowerCase().includes(q) || (i.subtitle?.toLowerCase().includes(q) ?? false),
    )

    return [...matchingPatients, ...matchingCommands]
  }, [query, worklistQuery.data, recent, navigate, onOpenTriage, currentPatientId])

  useEffect(() => {
    setActiveIdx(0)
  }, [items.length, query])

  if (!open) return null

  const execute = (item: PaletteItem | undefined) => {
    if (!item) return
    onClose()
    item.run()
  }

  return (
    <div
      className="fixed inset-0 z-[70] flex items-start justify-center bg-navy-ink/50 px-4 pt-[12vh] backdrop-blur-sm"
      onMouseDown={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Global command palette"
        onMouseDown={(e) => e.stopPropagation()}
        onKeyDown={(e) => {
          if (e.key === 'Escape') onClose()
          if (e.key === 'ArrowDown') {
            e.preventDefault()
            setActiveIdx((i) => Math.min(items.length - 1, i + 1))
          }
          if (e.key === 'ArrowUp') {
            e.preventDefault()
            setActiveIdx((i) => Math.max(0, i - 1))
          }
          if (e.key === 'Enter') {
            e.preventDefault()
            execute(items[activeIdx])
          }
        }}
        className="np-route-enter w-full max-w-xl overflow-hidden rounded-card border border-line bg-white/95 shadow-card-hover backdrop-blur-md"
      >
        <div className="flex items-center gap-3 border-b border-well-line px-4 py-3">
          <Search className="h-4 w-4 shrink-0 text-steel-blue" aria-hidden />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search patient name, ID (e.g. Meenakshi or NP-PT-00077), or page..."
            aria-label="Search patients, pages, or commands"
            className="w-full bg-transparent text-sm text-navy-ink placeholder:text-slate focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
            className="rounded p-1 text-slate hover:bg-chip-bg hover:text-navy-ink"
          >
            <X className="h-4 w-4" aria-hidden />
          </button>
        </div>

        <div className="max-h-[55vh] overflow-y-auto p-2">
          {items.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-slate">No matching patients or commands.</p>
          ) : (
            items.map((item, index) => {
              const active = index === activeIdx
              const showHeader = index === 0 || items[index - 1]?.group !== item.group
              return (
                <div key={item.id}>
                  {showHeader ? (
                    <p className="px-3 pb-1 pt-2 text-xs font-semibold uppercase tracking-wider text-slate">
                      {item.group}
                    </p>
                  ) : null}
                  <button
                    type="button"
                    onMouseEnter={() => setActiveIdx(index)}
                    onClick={() => execute(item)}
                    className={cn(
                      'flex w-full items-center justify-between gap-3 rounded-lg border-l-[3px] px-3 py-2.5 text-left transition-colors',
                      active
                        ? 'border-l-steel-blue bg-chip-bg/85 text-navy-ink'
                        : 'border-l-transparent text-body hover:bg-well',
                    )}
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="shrink-0">{item.badge}</span>
                      <div className="min-w-0">
                        <p className="truncate font-mono text-sm font-semibold text-navy-ink">{item.title}</p>
                        {item.subtitle ? <p className="truncate text-xs text-slate">{item.subtitle}</p> : null}
                      </div>
                    </div>
                    <ArrowRight
                      className={cn(
                        'h-3.5 w-3.5 shrink-0 text-steel-blue transition-opacity',
                        active ? 'opacity-100' : 'opacity-0',
                      )}
                      aria-hidden
                    />
                  </button>
                </div>
              )
            })
          )}
        </div>

        <footer className="flex items-center justify-between border-t border-well-line bg-well px-4 py-2 text-xs text-slate">
          <span>↑↓ Navigate · ↵ Select · Esc Close</span>
          <span className="font-mono">Ctrl+K</span>
        </footer>
      </div>
    </div>
  )
}
