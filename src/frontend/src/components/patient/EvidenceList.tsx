import { BookOpen } from 'lucide-react'
import type { Citation } from '../../api/types'
import { InteractiveCard } from '../ui/InteractiveCard'

function similarityWidth(score: number): number {
  const percent = score <= 1 ? score * 100 : score
  return Math.max(0, Math.min(100, percent))
}

export function EvidenceList({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) {
    return <p className="text-sm text-slate">No KDIGO citations were attached to this chart.</p>
  }
  return (
    <div className="np-dim-group grid grid-cols-1 items-stretch gap-6 lg:grid-cols-3">
      {citations.slice(0, 3).map((citation, idx) => {
        const width = similarityWidth(citation.similarity_score)
        return (
          <InteractiveCard
            key={citation.chunk_id}
            variant="elevated"
            style={{ animationDelay: `${idx * 40}ms` }}
            className="np-cascade-item flex h-full flex-col justify-between p-6"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <h3 className="flex items-center gap-2 text-sm font-semibold text-navy-ink">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-chip-bg text-navy-brand">
                    <BookOpen className="h-3.5 w-3.5" aria-hidden />
                  </span>
                  <span>{citation.title}</span>
                </h3>
                <span className="shrink-0 font-mono text-xs font-semibold tabular-nums text-navy-brand">
                  {width.toFixed(0)}%
                </span>
              </div>
              <p className="mt-1.5 font-mono text-xs text-slate">{citation.chunk_id}</p>
              <p className="mt-3 text-sm leading-relaxed text-body">{citation.excerpt}</p>
            </div>
            <p className="mt-4 rounded-card border border-well-line bg-well px-3.5 py-2.5 text-xs leading-relaxed text-navy-ink">
              <span className="font-semibold text-navy-brand">Order: </span>
              {citation.recommended_order}
            </p>
          </InteractiveCard>
        )
      })}
    </div>
  )
}
