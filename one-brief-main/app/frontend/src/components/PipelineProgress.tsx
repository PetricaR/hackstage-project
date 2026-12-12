/**
 * The pipeline, as a horizontal rail across the top of the workspace.
 *
 * It replaces the vertical sidebar list: the pipeline is the spine of this product, and a
 * marketer should be able to see all of it — where the brief is, what is running, what is
 * blocked on them — without it stealing a column from the work.
 */

import { AlertTriangle, Check, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

export type StageState = 'todo' | 'active' | 'running' | 'done' | 'blocked' | 'failed'

export interface Stage {
  /** Canonical pipeline stage number, or null for a sub-step of the stage above it. */
  n: number | null
  label: string
  /** What this stage did, shown under the label once it has a result. */
  detail?: string | null
  state: StageState
}

const NODE: Record<StageState, string> = {
  todo: 'border-line-strong bg-surface text-fg-subtle',
  active: 'border-primary bg-surface text-primary ring-4 ring-primary/12',
  running: 'border-primary bg-primary text-white ring-4 ring-primary/20',
  done: 'border-primary bg-primary text-white',
  blocked: 'border-warn bg-warn-tint text-warn ring-4 ring-warn/12',
  failed: 'border-bad bg-bad text-white ring-4 ring-bad/15',
}

const LABEL: Record<StageState, string> = {
  todo: 'text-fg-subtle',
  active: 'text-primary font-bold',
  running: 'text-primary font-bold',
  done: 'text-fg font-semibold',
  blocked: 'text-warn font-bold',
  failed: 'text-bad font-bold',
}

function Glyph({ stage }: { stage: Stage }) {
  if (stage.state === 'done') return <Check className="size-3.5" strokeWidth={3.5} aria-hidden />
  if (stage.state === 'running') return <Loader2 className="size-3.5 animate-spin" aria-hidden />
  if (stage.state === 'failed') return <AlertTriangle className="size-3.5" aria-hidden />
  if (stage.state === 'blocked') return <span className="text-[11px] font-bold">!</span>
  return <span className="text-[11px] font-bold tabular-nums">{stage.n ?? '·'}</span>
}

export function PipelineProgress({ stages, className }: { stages: Stage[]; className?: string }) {
  const done = stages.filter((s) => s.state === 'done').length

  return (
    <div className={cn('rounded-2xl border border-line bg-surface px-4 py-3.5 shadow-card', className)}>
      <div className="mb-3 flex items-baseline justify-between gap-4">
        <p className="text-[11px] font-bold tracking-[0.09em] text-fg-subtle uppercase">
          Generation pipeline
        </p>
        <p className="text-[11px] font-semibold text-fg-muted tabular-nums">
          {done}/{stages.length} complete
        </p>
      </div>

      <ol className="scrollbar-slim flex items-start gap-0 overflow-x-auto pb-1">
        {stages.map((stage, index) => (
          <li
            key={stage.label}
            className="flex min-w-0 flex-1 items-start"
            aria-current={stage.state === 'active' || stage.state === 'running' ? 'step' : undefined}
          >
            <div className="flex min-w-[84px] flex-1 flex-col items-center gap-1.5 px-1 text-center">
              <span
                className={cn(
                  'grid size-7 shrink-0 place-items-center rounded-full border-2 transition-all',
                  NODE[stage.state],
                )}
              >
                <Glyph stage={stage} />
              </span>
              <span className={cn('text-[11px] leading-tight', LABEL[stage.state])}>
                {stage.label}
              </span>
              {stage.detail && (
                <span className="text-[10px] leading-tight text-fg-subtle">{stage.detail}</span>
              )}
            </div>
            {index < stages.length - 1 && (
              <span
                className={cn(
                  'mt-3.5 h-0.5 w-3 shrink-0 rounded-full sm:w-4',
                  stage.state === 'done'
                    ? 'bg-primary'
                    : stage.state === 'failed'
                      ? 'bg-bad/40'
                      : 'bg-line',
                )}
              />
            )}
          </li>
        ))}
      </ol>
    </div>
  )
}
