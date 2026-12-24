import { useState } from 'react'
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { LabEvent } from '../../api/types'
import { EGFR_EHR_ALERT } from '../../constants'
import { formatEgfr, formatNumber } from '../../lib/format'
import { toTrajectoryPoints, trajectoryCaption, type TrajectoryPoint } from '../../lib/risk'
import { tokens } from '../../theme/tokens'
import { cn } from '../ui/cn'

function isPoint(value: unknown): value is TrajectoryPoint {
  return typeof value === 'object' && value !== null && 'egfr' in value && 'dateLabel' in value
}

function TrajectoryTooltip({
  active,
  payload,
}: {
  active?: boolean
  payload?: ReadonlyArray<{ payload?: unknown }>
}) {
  const raw = payload?.[0]?.payload
  if (!active || !isPoint(raw)) return null
  return (
    <div className="rounded-xl border border-line bg-white/95 px-3.5 py-2.5 text-xs text-body shadow-card-hover backdrop-blur-md">
      <p className="font-semibold text-navy-ink">{raw.dateLabel}</p>
      <div className="mt-1.5 space-y-0.5 font-mono tabular-nums">
        <p className="flex justify-between gap-4 text-slate">
          <span>Scr</span>
          <span className="font-semibold text-navy-ink">{formatNumber(raw.scr, 2)} mg/dL</span>
        </p>
        <p className="flex justify-between gap-4 text-slate">
          <span>eGFR</span>
          <span className="font-semibold text-navy-ink">{formatEgfr(raw.egfr)}</span>
        </p>
        <p className="flex justify-between gap-4 text-slate">
          <span>UACR</span>
          <span className="font-semibold text-navy-ink">
            {raw.uacr === null ? '—' : `${formatNumber(raw.uacr, 1)} mg/g`}
          </span>
        </p>
      </div>
      <p className="mt-1.5 border-t border-well-line pt-1 text-[12px] font-medium text-navy-brand">
        KDIGO {raw.gStage} / {raw.aStage}
      </p>
    </div>
  )
}

function LeftCutoffLabel({ viewBox }: { viewBox?: { x?: number; y?: number } }) {
  const x = (viewBox?.x ?? 0) + 8
  const y = (viewBox?.y ?? 0) - 10
  return (
    <g>
      <rect
        x={x}
        y={y - 12}
        width={114}
        height={20}
        rx={6}
        fill={tokens.card}
        stroke={tokens.crimsonBorder}
        strokeWidth={1}
      />
      <text x={x + 8} y={y + 2} textAnchor="start" fill={tokens.crimson} fontSize={12} fontWeight={600}>
        EHR &lt;60 Cutoff
      </text>
    </g>
  )
}

export function TrajectoryChart({
  labs,
  rapid,
  slope,
  method,
  volatility,
  chartHeightClass = 'h-72 sm:h-80',
  compactFooter = false,
}: {
  labs: LabEvent[]
  rapid: boolean
  slope: number
  method: string
  volatility: number
  chartHeightClass?: string
  compactFooter?: boolean
}) {
  const [showEgfr, setShowEgfr] = useState(true)
  const [showUacr, setShowUacr] = useState(true)

  const points = toTrajectoryPoints(labs)
  const maxEgfr = points.reduce((max, point) => Math.max(max, point.egfr), EGFR_EHR_ALERT)
  const domainMax = Math.ceil(maxEgfr / 10) * 10 + 12
  const first = points[0]
  const last = points[points.length - 1]
  const caption = trajectoryCaption(labs, slope)

  if (points.length === 0) {
    return <p className="px-4 py-8 text-sm text-slate">No lab history has been recorded for this patient.</p>
  }

  return (
    <div className="flex h-full flex-col justify-between">
      <div>
        {/* Clickable Interactive Legend + Compact Metric Chips */}
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowEgfr((v) => !v)}
              aria-pressed={showEgfr}
              className={cn(
                'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity',
                showEgfr ? 'border-line bg-well text-navy-ink' : 'border-line bg-card text-slate opacity-55',
              )}
            >
              <span className="h-2 w-2 rounded-full bg-navy-brand" aria-hidden />
              eGFR line
            </button>
            <button
              type="button"
              onClick={() => setShowUacr((v) => !v)}
              aria-pressed={showUacr}
              className={cn(
                'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity',
                showUacr ? 'border-line bg-well text-navy-ink' : 'border-line bg-card text-slate opacity-55',
              )}
            >
              <span className="h-2 w-2 rounded-sm bg-slate-blue" aria-hidden />
              UACR bars
            </button>
          </div>

          {!compactFooter ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full border border-well-line bg-well px-3 py-1 text-xs text-body">
                {method} slope{' '}
                <span
                  className={
                    slope < -5
                      ? 'font-mono font-semibold tabular-nums text-crimson'
                      : 'font-mono font-semibold tabular-nums text-navy-brand'
                  }
                >
                  {slope > 0 ? '+' : ''}
                  {slope.toFixed(2)}
                </span>
              </span>
              <span className="rounded-full border border-well-line bg-well px-3 py-1 text-xs text-slate">
                σ <span className="font-mono tabular-nums text-navy-ink">{volatility.toFixed(2)}</span>
              </span>
            </div>
          ) : null}
        </div>

        <div className={cn('w-full min-w-0', chartHeightClass)}>
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={points} margin={{ top: 24, right: 14, left: 0, bottom: 4 }}>
              <CartesianGrid stroke={tokens.wellLine} strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="dateLabel" tick={{ fill: tokens.mutedInk, fontSize: 12 }} interval="preserveStartEnd" />
              <YAxis
                yAxisId="egfr"
                domain={[0, domainMax]}
                tick={{ fill: tokens.mutedInk, fontSize: 12 }}
                width={46}
                label={{ value: 'eGFR', angle: -90, position: 'insideLeft', fill: tokens.mutedInk, fontSize: 12 }}
              />
              <YAxis
                yAxisId="uacr"
                orientation="right"
                tick={{ fill: tokens.mutedInk, fontSize: 12 }}
                width={46}
                label={{ value: 'UACR', angle: 90, position: 'insideRight', fill: tokens.mutedInk, fontSize: 12 }}
              />
              <Tooltip
                content={<TrajectoryTooltip />}
                cursor={{ stroke: tokens.slateBlue, strokeWidth: 1.5, strokeDasharray: '4 4' }}
              />
              {rapid && first && last && first.id !== last.id ? (
                <ReferenceArea
                  yAxisId="egfr"
                  x1={first.dateLabel}
                  x2={last.dateLabel}
                  fill={tokens.crimson}
                  fillOpacity={0.05}
                  ifOverflow="extendDomain"
                />
              ) : null}
              <ReferenceLine
                yAxisId="egfr"
                y={EGFR_EHR_ALERT}
                stroke={tokens.crimson}
                strokeDasharray="6 4"
                strokeWidth={1.75}
                label={<LeftCutoffLabel />}
              />
              {showUacr ? (
                <Bar
                  yAxisId="uacr"
                  dataKey="uacr"
                  fill={tokens.slateBlue}
                  fillOpacity={0.78}
                  radius={[3, 3, 0, 0]}
                  maxBarSize={24}
                  name="UACR"
                  isAnimationActive
                  animationDuration={520}
                  animationEasing="ease-out"
                />
              ) : null}
              {showEgfr ? (
                <Line
                  yAxisId="egfr"
                  type="monotone"
                  dataKey="egfr"
                  name="eGFR"
                  stroke={tokens.navyBrand}
                  strokeWidth={2.5}
                  dot={{ r: 3.5, fill: tokens.navyBrand, stroke: tokens.card, strokeWidth: 1.5 }}
                  activeDot={{ r: 6, fill: tokens.navyBrand, stroke: tokens.card, strokeWidth: 2 }}
                  isAnimationActive
                  animationBegin={60}
                  animationDuration={650}
                  animationEasing="ease-out"
                />
              ) : null}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Compact Formula Footer */}
      <div className="mt-3 border-t border-well-line pt-3">
        {compactFooter ? (
          <div className="flex flex-wrap items-center gap-2">
            <span
              title={`${method} annualized eGFR slope`}
              className="rounded-full border border-well-line bg-well px-2.5 py-0.5 font-mono text-[12px] text-body"
            >
              Δ/yr{' '}
              <span
                className={
                  slope < -5
                    ? 'font-semibold tabular-nums text-crimson'
                    : 'font-semibold tabular-nums text-navy-brand'
                }
              >
                {slope > 0 ? '+' : ''}
                {slope.toFixed(2)}
              </span>
            </span>
            <span
              title="Volatility (standard deviation of eGFR readings)"
              className="rounded-full border border-well-line bg-well px-2.5 py-0.5 font-mono text-[12px] text-slate"
            >
              σ <span className="tabular-nums text-navy-ink">{volatility.toFixed(2)}</span>
            </span>
            <span
              title={caption}
              className="rounded-full border border-well-line bg-well px-2.5 py-0.5 font-mono text-[12px] text-slate"
            >
              cutoff &lt;60
            </span>
          </div>
        ) : (
          <p className="text-[12px] leading-relaxed text-body">{caption}</p>
        )}
      </div>
    </div>
  )
}
