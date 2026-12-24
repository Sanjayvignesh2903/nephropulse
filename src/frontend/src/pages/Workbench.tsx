import { ArrowUpRight, Pin, Search, X } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useWorklistQuery } from '../api/queries'
import type { WorklistItem } from '../api/types'
import { PatientCanvas, type FlashState } from '../components/patient/PatientCanvas'
import { RiskBadge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { EmptyState } from '../components/ui/EmptyState'
import { InteractiveCard } from '../components/ui/InteractiveCard'
import { Skeleton } from '../components/ui/Skeleton'
import { cn } from '../components/ui/cn'
import { FLAGSHIP_PATIENT_ID, RAPID_PROGRESSION_LOSS } from '../constants'
import { formatProb } from '../lib/format'
import { usePatientLists } from '../lib/patientLists'
import { compareRiskTier, isSilentProgressor } from '../lib/risk'

type SortKey = 'risk_desc' | 'slope_asc' | 'egfr_asc' | 'tier'
type TierFilter = 'ALL' | 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'SILENT'

function riskBarColor(tier: string): string {
  if (tier === 'CRITICAL') return 'bg-crimson'
  if (tier === 'HIGH' || tier === 'MEDIUM' || tier === 'MODERATE') return 'bg-amber'
  return 'bg-steel-blue'
}

export function Workbench() {
  const { patientId } = useParams<{ patientId: string }>()
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const { pinned, togglePin } = usePatientLists()

  const initialRapid = searchParams.get('rapid') === '1'
  const initialTier = (searchParams.get('tier') as TierFilter | null) ?? 'ALL'
  const [rapidOnly, setRapidOnly] = useState(initialRapid)
  const [search, setSearch] = useState('')
  const [tierFilter, setTierFilter] = useState<TierFilter>(
    ['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'SILENT'].includes(initialTier) ? initialTier : 'ALL',
  )
  const [sortBy, setSortBy] = useState<SortKey>('risk_desc')
  const [flash, setFlash] = useState<FlashState>({ risk: false, slope: false })

  const worklistQuery = useWorklistQuery(rapidOnly)
  const rawList = worklistQuery.data ?? []

  useEffect(() => {
    setRapidOnly(searchParams.get('rapid') === '1')
    const urlTier = searchParams.get('tier') as TierFilter | null
    if (urlTier && ['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'SILENT'].includes(urlTier)) {
      setTierFilter(urlTier)
    }
  }, [searchParams])

  const byId = useMemo(() => new Map(rawList.map((item) => [item.patient_id, item])), [rawList])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    const rows = rawList.filter((item) => {
      if (
        q &&
        !item.patient_id.toLowerCase().includes(q) &&
        !(item.patient_name ?? '').toLowerCase().includes(q)
      ) {
        return false
      }
      if (tierFilter === 'SILENT') {
        if (!(item.is_rapid_progressor && item.latest_egfr >= 60)) return false
      } else if (tierFilter !== 'ALL' && item.risk_tier !== tierFilter) {
        return false
      }
      return true
    })
    return [...rows].sort((a, b) => {
      if (sortBy === 'slope_asc') return a.egfr_slope - b.egfr_slope
      if (sortBy === 'egfr_asc') return a.latest_egfr - b.latest_egfr
      if (sortBy === 'tier') return compareRiskTier(a.risk_tier, b.risk_tier)
      return b.xgb_risk_prob - a.xgb_risk_prob
    })
  }, [rawList, search, tierFilter, sortBy])

  const activePatientId =
    patientId ??
    (filtered.some((p) => p.patient_id === FLAGSHIP_PATIENT_ID) ? FLAGSHIP_PATIENT_ID : filtered[0]?.patient_id)

  const toggleRapid = () => {
    const next = !rapidOnly
    setRapidOnly(next)
    if (next) {
      setSearchParams({ rapid: '1' })
    } else {
      setSearchParams({})
    }
  }

  const handleIngested = (item: WorklistItem, before: { risk: number; slope: number }) => {
    setFlash({
      risk: item.xgb_risk_prob !== before.risk,
      slope: item.egfr_slope !== before.slope,
    })
    window.setTimeout(() => setFlash({ risk: false, slope: false }), 1800)
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Pinned Patients Strip */}
      {pinned.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2 rounded-card border border-line bg-card px-4 py-2 shadow-card">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-navy-brand">
            <Pin className="h-3.5 w-3.5" aria-hidden />
            Pinned patients
          </span>
          <span className="text-line">|</span>
          {pinned.map((pid) => {
            const match = byId.get(pid)
            const isActive = pid === activePatientId
            return (
              <div
                key={pid}
                className={cn(
                  'inline-flex items-center gap-1.5 rounded-full border pl-3 pr-1.5 py-1 text-xs transition-colors',
                  isActive
                    ? 'border-navy-brand bg-ice-blue/70 font-semibold text-navy-ink'
                    : 'border-line bg-well text-body hover:border-steel-blue',
                )}
              >
                <button
                  type="button"
                  onClick={() => navigate(`/workbench/${pid}${rapidOnly ? '?rapid=1' : ''}`)}
                  className="inline-flex items-center gap-1.5 font-mono"
                >
                  <span>{pid}</span>
                  {match ? (
                    <span className={match.risk_tier === 'CRITICAL' ? 'text-crimson' : 'text-slate'}>
                      {formatProb(match.xgb_risk_prob)}
                    </span>
                  ) : null}
                </button>
                <button
                  type="button"
                  onClick={() => togglePin(pid)}
                  aria-label={`Unpin ${pid}`}
                  className="rounded-full p-0.5 text-slate hover:bg-card hover:text-navy-ink"
                >
                  <X className="h-3 w-3" aria-hidden />
                </button>
              </div>
            )
          })}
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[364px_minmax(0,1fr)] lg:items-start">
        {/* Left Ranked Risk Worklist */}
        <InteractiveCard
          variant="static"
          style={{ animationDelay: '40ms' }}
          className="np-cascade-item flex flex-col overflow-hidden lg:sticky lg:top-4 lg:max-h-[calc(100vh-32px)]"
        >
          <div className="flex flex-col gap-3 border-b border-well-line bg-well p-4">
            <div className="flex items-center justify-between">
              <h2 className="text-[15px] font-semibold text-navy-ink">Ranked Worklist ({filtered.length})</h2>
              <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-navy-ink">
                <input
                  type="checkbox"
                  checked={rapidOnly}
                  onChange={toggleRapid}
                  className="h-3.5 w-3.5 rounded border-line text-navy-brand focus:ring-steel-blue"
                />
                Rapid only
              </label>
            </div>

            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-steel-blue" aria-hidden />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter by name or ID..."
                aria-label="Filter worklist by patient name or ID"
                className="h-9 w-full rounded-card border border-line bg-card pl-9 pr-3 text-sm text-navy-ink placeholder:text-slate"
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <select
                value={tierFilter}
                onChange={(e) => setTierFilter(e.target.value as TierFilter)}
                aria-label="Filter by tier"
                className="h-8 rounded-card border border-line bg-card px-2.5 text-xs text-navy-ink"
              >
                <option value="ALL">All tiers</option>
                <option value="CRITICAL">Critical tier</option>
                <option value="HIGH">High tier</option>
                <option value="MEDIUM">Medium tier</option>
                <option value="LOW">Low tier</option>
                <option value="SILENT">Silent G1/G2 only</option>
              </select>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as SortKey)}
                aria-label="Sort worklist"
                className="h-8 rounded-card border border-line bg-card px-2.5 text-xs text-navy-ink"
              >
                <option value="risk_desc">Sort: Risk ↓</option>
                <option value="slope_asc">Sort: Slope ↑</option>
                <option value="egfr_asc">Sort: eGFR ↑</option>
                <option value="tier">Sort: Tier</option>
              </select>
            </div>
          </div>

          <div className="np-dim-group flex flex-col divide-y divide-well-line overflow-y-auto p-1.5">
            {worklistQuery.isLoading ? (
              <div className="flex flex-col gap-2.5 p-3">
                {Array.from({ length: 7 }).map((_, i) => (
                  <Skeleton key={i} className="h-16" />
                ))}
              </div>
            ) : worklistQuery.isError ? (
              <EmptyState
                icon={Search}
                title="Worklist failed to load"
                hint={worklistQuery.error instanceof Error ? worklistQuery.error.message : 'Unable to reach worklist.'}
                action={<Button onClick={() => void worklistQuery.refetch()}>Retry</Button>}
              />
            ) : filtered.length === 0 ? (
              <EmptyState
                icon={Search}
                title="No patients match these filters"
                hint="Clear your search text or change tier filter to view the full worklist."
              />
            ) : (
              filtered.map((item, idx) => {
                const selected = item.patient_id === activePatientId
                const silent = isSilentProgressor(item.is_rapid_progressor, item.latest_egfr)
                const rapidSlope = item.egfr_slope < -RAPID_PROGRESSION_LOSS
                const isCritical = item.risk_tier === 'CRITICAL'
                const isPinned = pinned.includes(item.patient_id)
                const barAccent = isCritical ? 'bg-crimson' : 'bg-navy-brand'

                return (
                  <div
                    key={item.patient_id}
                    style={{ animationDelay: `${Math.min(idx, 12) * 40}ms` }}
                    className={cn(
                      'np-interactive-card np-card-clickable np-cascade-item group relative flex w-full flex-col gap-1.5 rounded-lg border-0 border-l-0 px-3.5 py-3 shadow-none transition-colors',
                      selected ? 'bg-selected-row' : 'bg-card hover:bg-hover-tint',
                    )}
                  >
                    {/* Sliding Left Accent Bar */}
                    <span
                      aria-hidden
                      className={cn(
                        'absolute bottom-0 left-0 top-0 w-[3px] rounded-l-lg transition-transform duration-150',
                        selected ? 'scale-x-100 bg-navy-brand' : cn('scale-x-0 group-hover:scale-x-100', barAccent),
                      )}
                    />

                    {/* Line 1: Patient ID + Silent ribbon left · Risk % + quick actions right */}
                    <div className="flex items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => navigate(`/workbench/${item.patient_id}${rapidOnly ? '?rapid=1' : ''}`)}
                        className="flex min-w-0 flex-1 items-center gap-1.5 text-left"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-sm font-bold text-navy-ink">
                            {item.patient_name || item.patient_id}
                          </p>
                          <span className="font-mono text-xs text-slate">{item.patient_id}</span>
                        </div>
                        {silent ? (
                          <span className="np-silent-ribbon rounded-full px-2 py-0.5 text-xs font-semibold">
                            Silent
                          </span>
                        ) : null}
                      </button>

                      <div className="flex items-center gap-1.5">
                        {/* Hover Quick Actions: Pin & Open */}
                        <div className="flex items-center gap-1 opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-within:opacity-100">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation()
                              togglePin(item.patient_id)
                            }}
                            aria-label={isPinned ? `Unpin ${item.patient_id}` : `Pin ${item.patient_id}`}
                            className={cn(
                              'rounded p-1 transition-colors hover:bg-chip-bg',
                              isPinned ? 'text-navy-brand' : 'text-slate',
                            )}
                          >
                            <Pin className="h-3.5 w-3.5" aria-hidden />
                          </button>
                          <button
                            type="button"
                            onClick={() => navigate(`/workbench/${item.patient_id}${rapidOnly ? '?rapid=1' : ''}`)}
                            aria-label={`Open ${item.patient_id}`}
                            className="rounded p-1 text-navy-brand transition-colors hover:bg-chip-bg"
                          >
                            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
                          </button>
                        </div>

                        {isCritical ? (
                          <span className="font-mono text-sm font-bold tabular-nums text-crimson">
                            {formatProb(item.xgb_risk_prob)}
                          </span>
                        ) : (
                          <span className="font-mono text-sm font-bold tabular-nums text-navy-ink">
                            {formatProb(item.xgb_risk_prob)}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Animated Risk Width Bar */}
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-well">
                      <div
                        className={cn('np-risk-bar h-full rounded-full', riskBarColor(item.risk_tier))}
                        style={{ width: `${Math.min(100, Math.max(5, item.xgb_risk_prob * 100))}%` }}
                      />
                    </div>

                    {/* Line 2: AgeSex · Stage · Slope left · RiskBadge / Pending right */}
                    <button
                      type="button"
                      onClick={() => navigate(`/workbench/${item.patient_id}${rapidOnly ? '?rapid=1' : ''}`)}
                      className="flex w-full items-center justify-between gap-2 text-left text-xs text-slate"
                    >
                      <span className="truncate font-mono tabular-nums">
                        {item.age}
                        {item.sex} · {item.kdigo_g_stage}/{item.kdigo_a_stage} ·{' '}
                        <span className={rapidSlope ? 'font-semibold text-crimson' : 'text-slate'}>
                          {item.egfr_slope > 0 ? '+' : ''}
                          {item.egfr_slope.toFixed(1)}/yr
                        </span>
                      </span>
                      <span className="flex shrink-0 items-center gap-1.5">
                        {isCritical ? <RiskBadge tier={item.risk_tier} /> : null}
                        {item.pending_actions_count > 0 ? (
                          <span className="inline-flex items-center gap-1 font-mono text-xs font-medium text-amber">
                            <span className="h-1.5 w-1.5 rounded-full bg-amber" aria-hidden />
                            {item.pending_actions_count} pending
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-xs text-emerald">
                            <span className="h-1.5 w-1.5 rounded-full bg-emerald" aria-hidden />
                            Reviewed
                          </span>
                        )}
                      </span>
                    </button>
                  </div>
                )
              })
            )}
          </div>
        </InteractiveCard>

        {/* Right Patient Clinical Workspace */}
        <div className="min-w-0">
          <PatientCanvas patientId={activePatientId} flash={flash} onIngested={handleIngested} />
        </div>
      </div>
    </div>
  )
}
