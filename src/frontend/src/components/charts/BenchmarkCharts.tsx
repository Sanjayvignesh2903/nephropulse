import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { humanizeKey } from '../../lib/format'
import type { ShapBar } from '../../lib/shap'
import { tokens } from '../../theme/tokens'
import { cn } from '../ui/cn'

export interface HoldoutRow {
  metric: string
  xgboost: number
  kfre: number
}

export function HoldoutChart({ rows }: { rows: HoldoutRow[] }) {
  const [showXgb, setShowXgb] = useState(true)
  const [showKfre, setShowKfre] = useState(true)

  return (
    <div className="flex flex-col">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setShowXgb((v) => !v)}
          aria-pressed={showXgb}
          className={cn(
            'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity',
            showXgb ? 'border-line bg-well text-navy-ink' : 'border-line bg-card text-slate opacity-55',
          )}
        >
          <span className="h-2 w-2 rounded-sm bg-navy-brand" aria-hidden />
          Longitudinal Risk
        </button>
        <button
          type="button"
          onClick={() => setShowKfre((v) => !v)}
          aria-pressed={showKfre}
          className={cn(
            'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity',
            showKfre ? 'border-line bg-well text-navy-ink' : 'border-line bg-card text-slate opacity-55',
          )}
        >
          <span className="h-2 w-2 rounded-sm bg-slate-blue" aria-hidden />
          Standard KFRE
        </button>
      </div>
      <div className="h-80 w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 8, right: 8, left: 0, bottom: 48 }}>
            <CartesianGrid stroke={tokens.wellLine} strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="metric"
              tick={{ fill: tokens.mutedInk, fontSize: 12 }}
              interval={0}
              angle={-28}
              textAnchor="end"
              height={76}
            />
            <YAxis tick={{ fill: tokens.mutedInk, fontSize: 12 }} />
            <Tooltip
              cursor={{ fill: 'rgba(193, 232, 255, 0.25)' }}
              contentStyle={{
                border: `1px solid ${tokens.line}`,
                borderRadius: 12,
                fontSize: 12,
                backgroundColor: 'rgba(255, 255, 255, 0.94)',
                color: tokens.navyInk,
              }}
              formatter={(value: number | string, name: string) => [
                typeof value === 'number' ? value.toFixed(4) : value,
                name,
              ]}
            />
            {showXgb ? (
              <Bar
                dataKey="xgboost"
                name="Longitudinal Risk"
                fill={tokens.navyBrand}
                radius={[4, 4, 0, 0]}
                isAnimationActive
                animationDuration={540}
                animationEasing="ease-out"
              />
            ) : null}
            {showKfre ? (
              <Bar
                dataKey="kfre"
                name="Standard KFRE"
                fill={tokens.slateBlue}
                radius={[4, 4, 0, 0]}
                isAnimationActive
                animationDuration={540}
                animationBegin={80}
                animationEasing="ease-out"
              />
            ) : null}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function GlobalShapChart({ rows }: { rows: ShapBar[] }) {
  const ordered = [...rows].sort((a, b) => a.value - b.value)
  return (
    <div className="w-full min-w-0" style={{ height: Math.max(320, ordered.length * 32) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={ordered} layout="vertical" margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
          <XAxis type="number" tick={{ fill: tokens.mutedInk, fontSize: 12 }} />
          <YAxis
            type="category"
            dataKey="feature"
            width={195}
            tick={{ fill: tokens.navyInk, fontSize: 12 }}
            tickFormatter={(value: string) => humanizeKey(value)}
            interval={0}
          />
          <Tooltip
            cursor={{ fill: 'rgba(193, 232, 255, 0.25)' }}
            contentStyle={{
              border: `1px solid ${tokens.line}`,
              borderRadius: 12,
              fontSize: 12,
              backgroundColor: 'rgba(255, 255, 255, 0.94)',
              color: tokens.navyInk,
            }}
            formatter={(value: number | string) => [
              typeof value === 'number' ? value.toFixed(4) : value,
              'Relative Impact',
            ]}
          />
          <Bar
            dataKey="value"
            name="Relative Impact"
            fill={tokens.navyBrand}
            radius={[4, 4, 4, 4]}
            isAnimationActive
            animationDuration={540}
            animationEasing="ease-out"
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
