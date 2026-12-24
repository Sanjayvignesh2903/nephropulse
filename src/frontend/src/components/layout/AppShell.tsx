import { useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  BookOpen,
  ChevronRight,
  ClipboardCheck,
  FileDown,
  LogOut,
  Plus,
  RefreshCw,
  Search,
  UserPlus,
  WifiOff,
  X,
} from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../../api/client'
import { queryKeys, useMetricsQuery } from '../../api/queries'
import { FLAGSHIP_PATIENT_ID } from '../../constants'
import { useAuth } from '../../context/AuthContext'
import { useOnline } from '../../context/ConnectivityContext'
import { useToast } from '../../context/ToastContext'
import { generatePatientClinicalPdf } from '../../lib/pdfReport'
import { NephroPulseLogo } from '../brand/NephroPulseLogo'
import { BenchmarkBarsIcon, OverviewStackIcon, WorkbenchFolderIcon } from '../brand/NavIcons'
import { TriagePatientModal } from '../patient/TriagePatientModal'
import { Button, buttonClass } from '../ui/Button'
import { cn } from '../ui/cn'
import { CommandPaletteModal } from './CommandPaletteModal'

interface NavItem {
  id: 'overview' | 'workbench' | 'benchmark' | 'approvals' | 'guide'
  to: string
  label: string
}

const RAIL_NAV: NavItem[] = [
  { id: 'overview', to: '/', label: 'Overview' },
  { id: 'workbench', to: '/workbench', label: 'Patient Workbench' },
  { id: 'benchmark', to: '/benchmark', label: 'Risk Accuracy' },
  { id: 'approvals', to: '/approvals', label: 'Care Review & Logs' },
  { id: 'guide', to: '/guide', label: 'How It Works' },
]

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
  return (name.replace(/[^A-Za-z]/g, '').slice(0, 2) || 'RN').toUpperCase()
}

function resolveRouteState(pathname: string): {
  activeId: NavItem['id']
  title: string
  purpose: string
  patientId?: string
} {
  if (pathname === '/' || pathname === '/overview') {
    return {
      activeId: 'overview',
      title: 'Clinical Overview',
      purpose: 'eGFR · Risk · Review',
    }
  }
  if (pathname.startsWith('/approvals')) {
    return {
      activeId: 'approvals',
      title: 'Care Reviews & Audit Log',
      purpose: 'Shared Nurse and Doctor decisions with permanent review history.',
    }
  }
  if (pathname.startsWith('/benchmark')) {
    return {
      activeId: 'benchmark',
      title: 'Risk Accuracy',
      purpose: 'Longitudinal Risk vs. Standard KFRE',
    }
  }
  if (pathname.startsWith('/guide')) {
    return {
      activeId: 'guide',
      title: 'How It Works',
      purpose: 'Clinical workflow, thresholds, and acknowledgements.',
    }
  }
  const match = /^\/workbench\/([^/]+)/.exec(pathname)
  return {
    activeId: 'workbench',
    title: 'Patient Workbench',
    purpose: 'Ranked risk list, lab trends, key risk factors, and care action review.',
    patientId: match?.[1],
  }
}

export function AppShell({ children }: { children: ReactNode }) {
  const online = useOnline()
  const { user, logout } = useAuth()
  const { push } = useToast()
  const queryClient = useQueryClient()
  const metricsQuery = useMetricsQuery()
  const location = useLocation()
  const navigate = useNavigate()

  const [triageOpen, setTriageOpen] = useState(false)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [offlineDismissed, setOfflineDismissed] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [downloadingPdf, setDownloadingPdf] = useState(false)

  useEffect(() => {
    setMobileNavOpen(false)
  }, [location.pathname])

  useEffect(() => {
    if (!mobileNavOpen) return
    const onEsc = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMobileNavOpen(false)
    }
    window.addEventListener('keydown', onEsc)
    return () => window.removeEventListener('keydown', onEsc)
  }, [mobileNavOpen])

  useEffect(() => {
    if (online) setOfflineDismissed(false)
  }, [online])

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setPaletteOpen((open) => !open)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const routeState = resolveRouteState(location.pathname)
  const metrics = metricsQuery.data
  const pendingCount = metrics?.pending_actions ?? 0
  const clinicianLabel = user ? `${user.full_name} · ${user.role}` : 'Clinician'
  const clinicianStamp = user ? `${user.clinician_id} · ${user.full_name} (${user.role})` : 'RN-104'
  const initials = getInitials(user?.full_name ?? 'RN')

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await queryClient.invalidateQueries()
      push('Updated patient and review records.', 'info')
    } finally {
      setRefreshing(false)
    }
  }

  const handleSignOut = () => {
    logout()
    push('Signed out cleanly.', 'info')
    navigate('/login')
  }

  const handleGlobalPdf = async () => {
    const targetId = routeState.patientId ?? FLAGSHIP_PATIENT_ID
    setDownloadingPdf(true)
    try {
      const patient = await queryClient.fetchQuery({
        queryKey: queryKeys.patient(targetId),
        queryFn: () => api.patient(targetId),
        staleTime: 60_000,
      })
      const auditRows = await queryClient
        .fetchQuery({
          queryKey: queryKeys.audit(targetId, 50),
          queryFn: () => api.audit(targetId, 50),
          staleTime: 30_000,
        })
        .catch(() => [])
      generatePatientClinicalPdf(patient, clinicianStamp, auditRows)
      push(`Clinical report downloaded for ${targetId}`, 'success')
    } catch {
      push(`Could not generate PDF report for ${targetId}`, 'error')
    } finally {
      setDownloadingPdf(false)
    }
  }

  return (
    <div className="flex min-h-screen w-full overflow-x-clip text-body">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-24 focus:top-4 focus:z-50 focus:rounded-card focus:border focus:border-line focus:bg-card focus:px-3 focus:py-2 focus:text-sm focus:text-navy-ink"
      >
        Skip to content
      </a>

      {/* Flex Push/Reflow Curved Left Navigation Rail */}
      <aside
        aria-label="Primary navigation rail"
        className="group/rail sticky top-3 my-3 ml-3 z-40 hidden h-[calc(100vh-24px)] w-[72px] shrink-0 flex-col justify-between rounded-rail border-r border-white/15 bg-navy-brand py-4 shadow-rail transition-[width] duration-[200ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:w-[232px] sm:flex"
      >
        <div className="flex flex-col gap-5 px-3">
          <Link to="/" className="flex items-center gap-3 overflow-hidden px-1.5 py-1">
            <NephroPulseLogo iconOnly size="md" inverted />
            <div className="min-w-0 opacity-0 transition-opacity duration-150 group-hover/rail:opacity-100">
              <div className="whitespace-nowrap text-[17px] leading-tight">
                <span className="font-display font-bold text-white">Nephro</span>
                <span className="font-sans font-medium text-ice-blue">Pulse</span>
              </div>
              <p className="truncate text-xs text-ice-blue/80">Kidney Care</p>
            </div>
          </Link>

          <nav aria-label="Primary" className="flex flex-col gap-1.5">
            {RAIL_NAV.map((item) => {
              const active = item.id === routeState.activeId

              const renderIcon = () => {
                if (item.id === 'overview') return <OverviewStackIcon active={active} />
                if (item.id === 'workbench') return <WorkbenchFolderIcon active={active} />
                if (item.id === 'benchmark') return <BenchmarkBarsIcon active={active} />
                if (item.id === 'approvals') {
                  return <ClipboardCheck className="h-5 w-5 shrink-0" strokeWidth={active ? 2.2 : 1.85} aria-hidden />
                }
                return <BookOpen className="h-5 w-5 shrink-0" strokeWidth={active ? 2.2 : 1.85} aria-hidden />
              }

              return (
                <Link
                  key={item.id}
                  to={item.to}
                  aria-label={item.label}
                  aria-current={active ? 'page' : undefined}
                  title={item.id === 'approvals' ? 'Pending care reviews' : item.label}
                  className={cn(
                    'relative flex h-11 items-center gap-3 rounded-xl px-2.5 transition-all duration-150',
                    active
                      ? 'border-l-[3px] border-l-white bg-ice-blue font-semibold text-navy-ink'
                      : 'border-l-[3px] border-l-transparent text-ice-blue hover:bg-white/10 hover:text-white',
                  )}
                >
                  <span className="relative flex w-6 shrink-0 items-center justify-center">
                    {renderIcon()}
                    {item.id === 'approvals' && pendingCount > 0 ? (
                      <span
                        title="Pending care reviews"
                        className="absolute -right-2.5 -top-2 flex h-[18px] min-w-[20px] items-center justify-center rounded-full bg-amber px-1 font-mono text-xs font-bold leading-none tabular-nums text-white shadow-sm group-hover/rail:hidden"
                      >
                        {pendingCount}
                      </span>
                    ) : null}
                  </span>

                  <span className="min-w-0 flex-1 truncate text-[13px] opacity-0 transition-opacity duration-150 group-hover/rail:opacity-100">
                    {item.label}
                  </span>

                  {item.id === 'approvals' && pendingCount > 0 ? (
                    <span
                      title="Pending care reviews"
                      className={cn(
                        'hidden shrink-0 rounded-full px-2 py-0.5 font-mono text-xs font-bold tabular-nums group-hover/rail:inline-flex',
                        active ? 'bg-crimson text-white' : 'bg-amber text-white',
                      )}
                    >
                      {pendingCount}
                    </span>
                  ) : null}
                </Link>
              )
            })}

            <button
              type="button"
              disabled={!online}
              aria-label="New Patient"
              onClick={() => setTriageOpen(true)}
              className="mt-2 flex h-11 items-center gap-3 overflow-hidden rounded-xl border border-ice-blue/25 bg-white/10 px-2.5 text-ice-blue transition-colors hover:bg-white/20 hover:text-white disabled:opacity-45"
            >
              <span className="flex w-6 shrink-0 items-center justify-center">
                <UserPlus className="h-5 w-5" aria-hidden />
              </span>
              <span className="truncate text-[13px] font-medium opacity-0 transition-opacity duration-150 group-hover/rail:opacity-100">
                New Patient
              </span>
            </button>
          </nav>
        </div>

        {/* Footer Controls */}
        <div className="flex flex-col gap-2 px-3">
          <div className="flex h-11 items-center gap-3 overflow-hidden rounded-xl px-2">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-ice-blue font-mono text-xs font-bold text-navy-ink">
              {initials}
            </span>
            <div className="min-w-0 opacity-0 transition-opacity duration-150 group-hover/rail:opacity-100">
              <p className="truncate text-xs font-semibold text-white">{user?.full_name ?? 'Clinician'}</p>
              <p className="truncate font-mono text-xs text-ice-blue/80">
                {user?.clinician_id ?? 'RN-104'} · {user?.role ?? 'Nurse'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => void handleRefresh()}
            aria-label="Refresh records"
            className="flex h-10 items-center gap-3 overflow-hidden rounded-xl px-2.5 text-ice-blue/85 transition-colors hover:bg-white/10 hover:text-white"
          >
            <span className="flex w-6 shrink-0 items-center justify-center">
              <RefreshCw className={cn('h-4 w-4', refreshing ? 'animate-spin' : '')} aria-hidden />
            </span>
            <span className="truncate text-[13px] opacity-0 transition-opacity duration-150 group-hover/rail:opacity-100">
              Refresh
            </span>
          </button>
        </div>
      </aside>

      {/* Right Main Workspace */}
      <div className="flex min-w-0 flex-1 flex-col transition-all duration-[220ms] ease-[cubic-bezier(0.22,1,0.36,1)]">
        {/* Mobile Header (tap the left icon to open slide-out navigation drawer) */}
        <header className="sticky top-0 z-40 bg-navy-brand px-3 py-2.5 text-white shadow-card sm:hidden">
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              aria-expanded={mobileNavOpen}
              className="flex items-center gap-2 rounded-control p-1 pr-2 text-left transition-colors active:bg-white/15"
            >
              <NephroPulseLogo size="sm" inverted />
            </button>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setPaletteOpen(true)}
                aria-label="Search patients"
                className="rounded-lg p-2 text-ice-blue hover:bg-white/10"
              >
                <Search className="h-4 w-4" aria-hidden />
              </button>
              <button
                type="button"
                onClick={handleSignOut}
                aria-label="Sign out"
                className="rounded-lg p-2 text-ice-blue hover:bg-white/10"
              >
                <LogOut className="h-4 w-4" aria-hidden />
              </button>
            </div>
          </div>
        </header>

        {/* Mobile Slide-Out Navigation Drawer */}
        {mobileNavOpen ? (
          <div className="fixed inset-0 z-50 flex sm:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
            <div
              className="fixed inset-0 bg-navy-ink/55 backdrop-blur-[2px]"
              onClick={() => setMobileNavOpen(false)}
              aria-hidden
            />
            <aside className="relative z-10 flex h-full w-[272px] max-w-[82vw] flex-col justify-between bg-navy-brand px-4 py-5 text-white shadow-rail">
              <div className="flex flex-col gap-5 overflow-y-auto">
                <div className="flex items-center justify-between gap-2 border-b border-white/15 pb-4">
                  <Link to="/" onClick={() => setMobileNavOpen(false)}>
                    <NephroPulseLogo size="sm" inverted />
                  </Link>
                  <button
                    type="button"
                    onClick={() => setMobileNavOpen(false)}
                    aria-label="Close navigation menu"
                    className="rounded-control p-1.5 text-ice-blue hover:bg-white/10 hover:text-white"
                  >
                    <X className="h-5 w-5" aria-hidden />
                  </button>
                </div>

                {metrics ? (
                  <div className="flex flex-wrap items-center gap-2 rounded-control border border-white/15 bg-white/10 px-3 py-2 font-mono text-[12px]">
                    <span className={cn('h-2 w-2 rounded-full', online ? 'bg-emerald' : 'bg-crimson')} aria-hidden />
                    <span>{metrics.total_patients} Pts</span>
                    <span className="text-ice-blue/60">·</span>
                    <span className="text-rose-300">{metrics.rapid_progressors} Rapid</span>
                    <span className="text-ice-blue/60">·</span>
                    <span className="text-amber-300">{metrics.pending_actions} Pend</span>
                  </div>
                ) : null}

                <nav aria-label="Mobile navigation" className="flex flex-col gap-1.5">
                  {RAIL_NAV.map((item) => {
                    const active = item.id === routeState.activeId
                    const renderIcon = () => {
                      if (item.id === 'overview') return <OverviewStackIcon active={active} />
                      if (item.id === 'workbench') return <WorkbenchFolderIcon active={active} />
                      if (item.id === 'benchmark') return <BenchmarkBarsIcon active={active} />
                      if (item.id === 'approvals') {
                        return <ClipboardCheck className="h-5 w-5 shrink-0" strokeWidth={active ? 2.2 : 1.85} aria-hidden />
                      }
                      return <BookOpen className="h-5 w-5 shrink-0" strokeWidth={active ? 2.2 : 1.85} aria-hidden />
                    }
                    return (
                      <Link
                        key={item.id}
                        to={item.to}
                        onClick={() => setMobileNavOpen(false)}
                        aria-current={active ? 'page' : undefined}
                        className={cn(
                          'flex h-11 items-center gap-3 rounded-control px-3 text-[14px] transition-colors',
                          active
                            ? 'bg-ice-blue font-semibold text-navy-ink'
                            : 'text-ice-blue hover:bg-white/10 hover:text-white',
                        )}
                      >
                        <span className="flex w-6 shrink-0 items-center justify-center">{renderIcon()}</span>
                        <span className="min-w-0 flex-1 truncate">{item.label}</span>
                        {item.id === 'approvals' && pendingCount > 0 ? (
                          <span
                            className={cn(
                              'shrink-0 rounded-full px-2 py-0.5 font-mono text-[12px] font-bold tabular-nums',
                              active ? 'bg-crimson text-white' : 'bg-amber text-white',
                            )}
                          >
                            {pendingCount}
                          </span>
                        ) : null}
                      </Link>
                    )
                  })}

                  <button
                    type="button"
                    disabled={!online}
                    onClick={() => {
                      setMobileNavOpen(false)
                      setTriageOpen(true)
                    }}
                    className="mt-2 flex h-11 items-center gap-3 rounded-control border border-ice-blue/30 bg-white/10 px-3 text-[14px] font-semibold text-white hover:bg-white/20 disabled:opacity-45"
                  >
                    <UserPlus className="h-5 w-5 shrink-0" aria-hidden />
                    <span>New Patient</span>
                  </button>
                </nav>

                <div className="flex items-center gap-2 border-t border-white/15 pt-4">
                  <button
                    type="button"
                    disabled={downloadingPdf}
                    onClick={() => {
                      setMobileNavOpen(false)
                      void handleGlobalPdf()
                    }}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-control border border-white/20 bg-white/10 px-3 py-2 text-[12px] font-semibold text-white hover:bg-white/20 disabled:opacity-50"
                  >
                    <FileDown className="h-4 w-4" aria-hidden />
                    PDF Report
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileNavOpen(false)
                      void handleRefresh()
                    }}
                    className="flex items-center justify-center gap-1.5 rounded-control border border-white/20 bg-white/10 px-3 py-2 text-[12px] font-semibold text-white hover:bg-white/20"
                  >
                    <RefreshCw className={cn('h-4 w-4', refreshing ? 'animate-spin' : '')} aria-hidden />
                    Refresh
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between gap-2 border-t border-white/15 pt-4">
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ice-blue font-mono text-xs font-bold text-navy-ink">
                    {initials}
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-[13px] font-semibold text-white">{user?.full_name ?? 'Clinician'}</p>
                    <p className="truncate font-mono text-[12px] text-ice-blue/80">
                      {user?.clinician_id ?? 'RN-104'} · {user?.role ?? 'Nurse'}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setMobileNavOpen(false)
                    handleSignOut()
                  }}
                  aria-label="Sign out"
                  className="rounded-control p-2 text-ice-blue hover:bg-white/10 hover:text-white"
                >
                  <LogOut className="h-4 w-4" aria-hidden />
                </button>
              </div>
            </aside>
          </div>
        ) : null}

        {/* Static Single-Row Horizontal Split Top Header (Two Side-by-Side Flat Cards) */}
        <header className="mx-4 mt-4 hidden flex-col gap-4 sm:mx-6 sm:flex lg:flex-row lg:items-stretch">
          {/* Left Capsule: Brand */}
          <Link
            to="/"
            className="np-liquid-glass flex shrink-0 items-center gap-3 rounded-card px-4 py-2.5 transition-colors duration-150 hover:border-teal"
          >
            <NephroPulseLogo size="sm" showSubtitle={false} />
            <div className="hidden border-l border-line pl-3 leading-tight xl:block">
              <p className="whitespace-nowrap text-[12px] font-semibold text-navy-ink">Early Kidney Care</p>
              <p className="whitespace-nowrap text-[12px] text-slate">Clinical Monitoring</p>
            </div>
          </Link>

          {/* Right Capsule: Status Counters, Operational Actions & Clinician Session */}
          <div className="np-liquid-glass flex min-w-0 flex-1 flex-wrap items-center justify-between gap-3 rounded-card px-4 py-2">
            {metrics ? (
              <div
                aria-label="Clinical status counters"
                className="flex flex-wrap items-center gap-2 whitespace-nowrap text-xs"
              >
                <span className={cn('h-2 w-2 rounded-full', online ? 'bg-emerald' : 'bg-crimson')} aria-hidden />
                <span className="font-mono font-semibold tabular-nums text-navy-ink">
                  {metrics.total_patients} Patients
                </span>
                <span className="text-slate">·</span>
                <span className="font-mono font-semibold tabular-nums text-crimson">
                  {metrics.rapid_progressors} Rapid
                </span>
                <span className="text-slate">·</span>
                <span className="font-mono font-semibold tabular-nums text-amber">
                  {metrics.pending_actions} Pending
                </span>
              </div>
            ) : (
              <span className="text-xs text-slate">Loading counts…</span>
            )}

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => setPaletteOpen(true)}
                className="np-well inline-flex h-9 shrink-0 items-center gap-2 whitespace-nowrap rounded-control px-3 text-[12px] text-body"
              >
                <Search className="h-3.5 w-3.5 text-slate" aria-hidden />
                <span className="hidden 2xl:inline">Search</span>
                <kbd className="rounded border border-line bg-card px-1.5 py-0.5 font-mono text-[12px] font-semibold text-navy-ink">
                  Ctrl K
                </kbd>
              </button>

              <Button
                variant="outline"
                loading={downloadingPdf}
                onClick={() => void handleGlobalPdf()}
                className="h-9 shrink-0 whitespace-nowrap px-3 text-[12px]"
              >
                <FileDown className="h-3.5 w-3.5" aria-hidden />
                PDF
              </Button>

              <Button
                disabled={!online}
                onClick={() => setTriageOpen(true)}
                className="h-9 shrink-0 whitespace-nowrap px-3 text-[12px]"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden />
                New
              </Button>

              <span className="hidden h-5 w-px bg-line md:block" aria-hidden />

              <span className="whitespace-nowrap rounded-control border border-well-line bg-well px-2.5 py-1 text-[12px] font-semibold text-navy-ink">
                {clinicianLabel}
              </span>

              <button
                type="button"
                onClick={handleSignOut}
                className="inline-flex h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-control border border-line bg-card px-2.5 text-[12px] font-semibold text-slate transition-colors hover:border-crimson/50 hover:bg-crimson-tint hover:text-crimson"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden />
                Sign Out
              </button>
            </div>
          </div>
        </header>

        {/* Offline Floating Notice */}
        {!online && !offlineDismissed ? (
          <div
            role="status"
            className="np-toast-enter fixed right-4 top-28 z-[65] flex max-w-sm items-start gap-2.5 rounded-card border border-crimson-border border-l-4 border-l-crimson bg-card px-4 py-3 text-xs text-navy-ink shadow-card-hover"
          >
            <WifiOff className="mt-0.5 h-4 w-4 shrink-0 text-crimson" aria-hidden />
            <div className="min-w-0 flex-1">
              <p className="font-semibold text-crimson">Connection unavailable</p>
              <p className="text-slate">Showing last loaded patient records.</p>
            </div>
            <button
              type="button"
              onClick={() => setOfflineDismissed(true)}
              aria-label="Dismiss offline notice"
              className="rounded p-0.5 text-slate hover:bg-well"
            >
              <X className="h-4 w-4" aria-hidden />
            </button>
          </div>
        ) : null}

        {/* Page Title, Breadcrumb & Content */}
        <div className="mx-auto flex w-full max-w-content flex-1 flex-col px-4 pb-10 pt-6 sm:px-6">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <div className="min-w-0">
              <nav aria-label="Breadcrumb" className="mb-1.5 flex items-center gap-1.5 text-xs text-slate">
                <Link to="/" className="font-medium text-steel-blue hover:text-navy-brand hover:underline">
                  Home
                </Link>
                {routeState.activeId !== 'overview' ? (
                  <>
                    <ChevronRight className="h-3.5 w-3.5 text-slate" aria-hidden />
                    <Link
                      to={
                        routeState.activeId === 'workbench'
                          ? '/workbench'
                          : routeState.activeId === 'approvals'
                            ? '/approvals'
                            : routeState.activeId === 'guide'
                              ? '/guide'
                              : '/benchmark'
                      }
                      className={cn(
                        routeState.patientId
                          ? 'font-medium text-steel-blue hover:text-navy-brand hover:underline'
                          : 'font-semibold text-navy-ink',
                      )}
                    >
                      {routeState.activeId === 'workbench'
                        ? 'Workbench'
                        : routeState.activeId === 'approvals'
                          ? 'Care Reviews'
                          : routeState.activeId === 'guide'
                            ? 'How It Works'
                            : 'Risk Accuracy'}
                    </Link>
                  </>
                ) : null}
                {routeState.patientId ? (
                  <>
                    <ChevronRight className="h-3.5 w-3.5 text-slate" aria-hidden />
                    <span className="font-mono font-semibold text-navy-ink">{routeState.patientId}</span>
                  </>
                ) : null}
              </nav>
              <h1 className="font-display text-[28px] font-semibold leading-[36px] tracking-[-0.01em] text-navy-ink">
                {routeState.title}
              </h1>
              <p className="mt-1 max-w-[70ch] text-[14px] text-body">{routeState.purpose}</p>
            </div>

            {routeState.patientId ? (
              <Link
                to="/workbench"
                className={buttonClass('ghost', 'h-8 px-3 text-xs font-medium text-navy-brand')}
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
                Back to list
              </Link>
            ) : null}
          </div>

          <main id="main" className="min-w-0 flex-1">
            <div key={location.pathname} className="np-route-enter">
              {children}
            </div>
          </main>
        </div>
      </div>

      <TriagePatientModal open={triageOpen} onClose={() => setTriageOpen(false)} />
      <CommandPaletteModal
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        onOpenTriage={() => setTriageOpen(true)}
        currentPatientId={routeState.patientId}
      />
    </div>
  )
}
