import { Bar, BarChart, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { ShapDriver } from '../../api/types'
import { formatFeatureValue, formatProb, humanizeKey } from '../../lib/format'
import { tokens } from '../../theme/tokens'

interface ShapRow {
  label: string
  feature: string
  shap: number
  direction: string
  valueLabel: string
}

function isRow(value: unknown): value is ShapRow {
  return typeof value === 'object' && value !== null && 'shap' in value && 'label' in value
}

function ShapTooltip({
  active,
  payload,
}: {
  active?: boolean
  payload?: ReadonlyArray<{ payload?: unknown }>
}) {
  const raw = payload?.[0]?.payload
  if (!active || !isRow(raw)) return null
  const impact = raw.shap > 0 ? `+${raw.shap.toFixed(3)}` : raw.shap.toFixed(3)
  return (
    <div className="rounded-xl border border-line bg-white/95 px-3.5 py-2.5 text-xs text-body shadow-card-hover backdrop-blur-md">
      <p className="font-semibold text-navy-ink">{raw.label}</p>
      <p className="mt-1 font-mono tabular-nums text-navy-ink">Impact {impact}</p>
      <p className={raw.shap >= 0 ? 'mt-0.5 font-semibold text-crimson' : 'mt-0.5 font-semibold text-emerald'}>
        {raw.direction === 'PROTECTIVE'
          ? 'Protective factor'
          : raw.direction === 'RISK_INCREASING'
            ? 'Risk increasing'
            : raw.direction}
      </p>
    </div>
  )
}

export function ShapChart({
  riskDrivers,
  protectiveDrivers,
  baseValue: _baseValue,
  predicted,
}: {
  riskDrivers: ShapDriver[]
  protectiveDrivers: ShapDriver[]
  baseValue: number
  predicted: number
}) {
  const rows: ShapRow[] = [...riskDrivers, ...protectiveDrivers]
    .map((driver) => ({
      label: `${humanizeKey(driver.feature)} = ${formatFeatureValue(driver.feature_value)}`,
      feature: driver.feature,
      shap: driver.shap_value,
      direction: driver.direction,
      valueLabel: formatFeatureValue(driver.feature_value),
    }))
    .sort((a, b) => Math.abs(a.shap) - Math.abs(b.shap))

  if (rows.length === 0) {
    return <p className="text-sm text-slate">No local TreeSHAP drivers were returned for this patient.</p>
  }

  const maxAbs = rows.reduce((max, row) => Math.max(max, Math.abs(row.shap)), 0.1)

  return (
    <div className="flex h-full flex-col justify-between">
      <div className="h-72 w-full min-w-0 sm:h-80" style={{ height: Math.max(280, rows.length * 36) }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} layout="vertical" margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
            <XAxis
              type="number"
              domain={[-maxAbs * 1.15, maxAbs * 1.15]}
              tick={{ fill: tokens.mutedInk, fontSize: 12 }}
            />
            <YAxis
              type="category"
              dataKey="label"
              width={205}
              tick={{ fill: tokens.navyInk, fontSize: 12 }}
              interval={0}
            />
            <Tooltip content={<ShapTooltip />} cursor={{ fill: 'rgba(193, 232, 255, 0.25)' }} />
            <ReferenceLine x={0} stroke={tokens.navyInk} strokeOpacity={0.7} />
            <Bar
              dataKey="shap"
              radius={[3, 3, 3, 3]}
              isAnimationActive
              animationDuration={540}
              animationEasing="ease-out"
            >
              {rows.map((row) => (
                <Cell key={row.feature} fill={row.shap >= 0 ? tokens.crimson : tokens.emerald} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-3 border-t border-well-line pt-3">
        <p className="text-xs text-slate">
          Coral-crimson bars raise risk (right). Emerald bars are protective (left).
        </p>
        <p className="mt-1 font-mono text-xs font-semibold tabular-nums text-navy-ink">
          Overall Risk Score: {formatProb(predicted)}
        </p>
      </div>
    </div>
  )
}
