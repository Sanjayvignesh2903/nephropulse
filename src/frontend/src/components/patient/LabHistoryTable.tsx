import { AlertTriangle } from 'lucide-react'
import type { LabEvent } from '../../api/types'
import { HYPERKALEMIA_BLOCK } from '../../constants'
import { formatDate, formatEgfr, formatNumber } from '../../lib/format'

function cell(value: number | null | undefined, digits: number): string {
  if (value === null || value === undefined) return '—'
  return formatNumber(value, digits)
}

export function LabHistoryTable({ labs }: { labs: LabEvent[] }) {
  const rows = [...labs].sort((a, b) => a.measurement_date.localeCompare(b.measurement_date))
  const latestId = rows[rows.length - 1]?.lab_event_id
  const showBun = rows.some((row) => row.bun !== null && row.bun !== undefined)
  if (rows.length === 0) {
    return <p className="text-sm text-slate">No lab rows yet. Simulate a lab arrival to add one.</p>
  }
  return (
    <div className="max-h-96 overflow-auto rounded-card border border-line bg-card">
      <table className="w-full min-w-[760px] border-collapse text-left text-[14px]">
        <caption className="sr-only">Raw lab history. The latest visit is highlighted.</caption>
        <thead className="sticky top-0 z-10 bg-well text-[12px] uppercase tracking-wide text-slate">
          <tr className="border-b border-line">
            <th scope="col" className="px-4 py-2.5 font-semibold">Date</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">eGFR</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">UACR</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">Scr</th>
            {showBun ? <th scope="col" className="px-4 py-2.5 text-right font-semibold">BUN</th> : null}
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">SBP/DBP</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">HbA1c</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">K+</th>
            <th scope="col" className="px-4 py-2.5 text-right font-semibold">KDIGO G/A</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => {
            const highK = row.potassium !== null && row.potassium >= HYPERKALEMIA_BLOCK
            const latest = row.lab_event_id === latestId
            return (
              <tr
                key={row.lab_event_id}
                className={
                  latest
                    ? 'h-10 border-b border-well-line border-l-[3px] border-l-teal bg-selected-row'
                    : 'h-10 border-b border-well-line transition-colors hover:bg-hover-tint'
                }
              >
                <td className="px-4 py-2.5 text-navy-ink">
                  {formatDate(row.measurement_date)}
                  {latest ? <span className="ml-1.5 font-mono text-xs font-semibold text-navy-brand">· Latest</span> : null}
                </td>
                <td className="px-4 py-2.5 text-right font-mono font-semibold tabular-nums text-navy-ink">
                  {formatEgfr(row.egfr_calculated)}
                </td>
                <td className="px-4 py-2.5 text-right font-mono tabular-nums text-body">{cell(row.uacr, 1)}</td>
                <td className="px-4 py-2.5 text-right font-mono tabular-nums text-body">
                  {formatNumber(row.serum_creatinine, 2)}
                </td>
                {showBun ? (
                  <td className="px-4 py-2.5 text-right font-mono tabular-nums text-body">{cell(row.bun, 1)}</td>
                ) : null}
                <td className="px-4 py-2.5 text-right font-mono tabular-nums text-body">
                  {row.systolic_bp === null ? '—' : Math.round(row.systolic_bp)}/
                  {row.diastolic_bp === null ? '—' : Math.round(row.diastolic_bp)}
                </td>
                <td className="px-4 py-2.5 text-right font-mono tabular-nums text-body">{cell(row.hba1c, 1)}</td>
                <td
                  className={`px-4 py-2.5 text-right font-mono tabular-nums ${highK ? 'font-semibold text-amber' : 'text-body'}`}
                >
                  <span className="inline-flex items-center justify-end gap-1">
                    {highK ? <AlertTriangle className="h-3 w-3 shrink-0 text-amber" aria-hidden /> : null}
                    {cell(row.potassium, 1)}
                    {highK ? <span className="text-xs">High K+</span> : null}
                  </span>
                </td>
                <td className="px-4 py-2.5 text-right font-mono text-xs text-slate">
                  {row.kdigo_g_stage}/{row.kdigo_a_stage}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
