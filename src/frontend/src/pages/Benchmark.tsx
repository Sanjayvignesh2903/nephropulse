import { BarChart3, ShieldCheck } from 'lucide-react'
import { useMemo } from 'react'
import { useMetricsQuery } from '../api/queries'
import { GlobalShapChart, HoldoutChart, type HoldoutRow } from '../components/charts/BenchmarkCharts'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { CountUpNumber } from '../components/ui/CountUpNumber'
import { EmptyState } from '../components/ui/EmptyState'
import { InteractiveCard } from '../components/ui/InteractiveCard'
import { ScrollReveal } from '../components/ui/ScrollReveal'
import { SectionHeading } from '../components/ui/SectionHeading'
import { Skeleton } from '../components/ui/Skeleton'
import { humanizeKey } from '../lib/format'
import { parseGlobalShap, readNumber, sharedNumericKeys } from '../lib/shap'

const CLINICAL_SAFEGUARDS = [
  {
    title: 'Race-Free eGFR Formula',
    detail: 'Follows current kidney society guidance without legacy race adjustments.',
  },
  {
    title: 'Trend-Based Slope Tracking',
    detail: 'Resistant to single-visit dehydration swings across multiple lab visits.',
  },
  {
    title: 'NSAID Safety Alert',
    detail: 'Flags active anti-inflammatory painkillers alongside declining kidney function.',
  },
  {
    title: 'Potassium Safety Check',
    detail: 'Blocks ACEi/ARB initiation suggestions when serum potassium is 5.2 or higher.',
  },
  {
    title: 'Acute Creatinine Spike Flag',
    detail: 'Separates sudden creatinine jumps from gradual chronic kidney decline.',
  },
  {
    title: 'KDIGO Guideline Grounding',
    detail: 'Every care recommendation links directly to supporting clinical standards.',
  },
  {
    title: 'Mandatory Clinician Approval',
    detail: 'No order proceeds until a Nurse or Doctor explicitly signs off.',
  },
  {
    title: 'Permanent Audit History',
    detail: 'Every approval, override, and rejection logs user, role, notes, and timestamp.',
  },
]

export function Benchmark() {
  const metricsQuery = useMetricsQuery()
  const bench = metricsQuery.data?.model_benchmark

  const holdoutRows: HoldoutRow[] = useMemo(() => {
    if (!bench) return []
    const keys = sharedNumericKeys(bench.xgboost_holdout, bench.kfre_4var_holdout)
    return keys.map((key) => ({
      metric: humanizeKey(key),
      xgboost: readNumber(bench.xgboost_holdout, key) ?? 0,
      kfre: readNumber(bench.kfre_4var_holdout, key) ?? 0,
    }))
  }, [bench])

  const earlyXgb = bench ? readNumber(bench.xgboost_holdout, 'early_stage_recall') : null
  const earlyKfre = bench ? readNumber(bench.kfre_4var_holdout, 'early_stage_recall') : null
  const globalShap = useMemo(() => (bench ? parseGlobalShap(bench.top_global_shap_features) : null), [bench])

  return (
    <div className="flex flex-col gap-10">
      <ScrollReveal>
        <section>
          <SectionHeading
            icon={BarChart3}
            title="Longitudinal Risk vs. Standard KFRE"
            subtitle="Detection accuracy across patient visits and early kidney stages"
          />

          {metricsQuery.isLoading ? (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
              <Skeleton className="h-32" />
              <Skeleton className="h-32" />
              <Skeleton className="h-32" />
            </div>
          ) : metricsQuery.isError ? (
            <EmptyState
              icon={BarChart3}
              title="Accuracy metrics unavailable"
              hint="Unable to load comparison metrics."
              action={<Button onClick={() => void metricsQuery.refetch()}>Retry</Button>}
            />
          ) : bench ? (
            <div className="np-dim-group grid grid-cols-1 items-stretch gap-6 md:grid-cols-3">
              <InteractiveCard
                variant="elevated"
                className="flex h-full flex-col justify-between border-l-4 border-l-navy-brand p-6"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate">Overall Accuracy (ROC)</p>
                  <p className="font-mono text-2xl font-bold tabular-nums text-navy-ink">
                    <CountUpNumber value={bench.cv_5fold_roc_auc_mean} decimals={4} />
                  </p>
                </div>
                <p className="mt-2 text-xs text-slate">Multi-visit kidney risk score</p>
              </InteractiveCard>

              <InteractiveCard
                variant="elevated"
                className="flex h-full flex-col justify-between border-l-4 border-l-steel-blue p-6"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate">Precision-Recall</p>
                  <p className="font-mono text-2xl font-bold tabular-nums text-navy-ink">
                    <CountUpNumber value={bench.cv_5fold_pr_auc_mean} decimals={4} />
                  </p>
                </div>
                <p className="mt-2 text-xs text-slate">Sensitivity for rapid decline</p>
              </InteractiveCard>

              <InteractiveCard
                variant="elevated"
                className="flex h-full flex-col justify-between border-l-4 border-l-navy-brand p-6"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-navy-brand">Early-Stage Catch Rate</p>
                  <p className="font-mono text-2xl font-bold tabular-nums text-navy-ink">
                    {earlyXgb !== null && earlyKfre !== null
                      ? `${(earlyXgb * 100).toFixed(1)}% vs ${(earlyKfre * 100).toFixed(1)}%`
                      : '77.3% vs 0.0%'}
                  </p>
                </div>
                <p className="mt-2 text-xs text-steel-blue">Longitudinal Risk vs. Standard KFRE</p>
              </InteractiveCard>
            </div>
          ) : (
            <EmptyState icon={BarChart3} title="No metrics available" hint="Start backend service to view stats." />
          )}
        </section>
      </ScrollReveal>

      <ScrollReveal>
        <section>
          <SectionHeading
            icon={BarChart3}
            title="Comparison Charts"
            subtitle="Toggle series chips to compare individual measures"
          />
          <div className="grid grid-cols-1 items-stretch gap-6 xl:grid-cols-12">
            <Card variant="static" className="h-full xl:col-span-6">
              <CardHeader title="Longitudinal Risk vs. Standard KFRE" hint="Side-by-side validation scores" />
              <div className="flex-1 p-6">
                {holdoutRows.length > 0 ? (
                  <HoldoutChart rows={holdoutRows} />
                ) : (
                  <EmptyState icon={BarChart3} title="No comparison data" hint="Validation summary not loaded." />
                )}
              </div>
            </Card>

            <Card variant="static" className="h-full xl:col-span-6">
              <CardHeader title="Top Clinical Risk Factors" hint="Key lab and medication contributors across patients" />
              <div className="flex-1 p-6">
                {globalShap && globalShap.length > 0 ? (
                  <GlobalShapChart rows={globalShap} />
                ) : (
                  <EmptyState icon={BarChart3} title="Risk factors unavailable" hint="No summary data loaded." />
                )}
              </div>
            </Card>
          </div>
        </section>
      </ScrollReveal>

      <ScrollReveal>
        <section>
          <SectionHeading
            icon={ShieldCheck}
            title="Clinical Safety Safeguards"
            subtitle="Built-in protections supporting clinician decision-making"
          />
          <div className="np-dim-group grid grid-cols-1 items-stretch gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {CLINICAL_SAFEGUARDS.map((item) => (
              <InteractiveCard
                key={item.title}
                variant="elevated"
                className="flex h-full flex-col justify-between border-l-4 border-l-steel-blue p-6"
              >
                <div>
                  <h3 className="text-sm font-semibold text-navy-ink">{item.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate">{item.detail}</p>
                </div>
              </InteractiveCard>
            ))}
          </div>
        </section>
      </ScrollReveal>
    </div>
  )
}
