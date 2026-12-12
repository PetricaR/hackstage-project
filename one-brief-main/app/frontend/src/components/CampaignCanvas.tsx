/**
 * Where the artwork is actually looked at.
 *
 * Three things the old two-thumbnails-in-a-card treatment could not do, and which are the
 * whole point of the screen someone signs a visual off on:
 *
 *  - mount it on a dark plate at the aspect ratio the brief asked for, so colour and crop
 *    read as they will on the channel rather than as a letterboxed thumbnail;
 *  - wipe between the generated scene and the finished composite, because the difference
 *    between them is the one claim this app makes — that the product is real pixels;
 *  - show where the packshot was anchored, over the image, instead of as two percentages
 *    in a caption.
 */

import { Crosshair, Download, Maximize2 } from 'lucide-react'
import { useCallback, useRef, useState } from 'react'
import { AspectBox, AssetImage, Badge, SegmentedControl, Switch } from '@/components/ui'
import { DEFAULT_FORMAT, formatSpec } from '@/lib/formats'
import { cn } from '@/lib/utils'

type View = 'final' | 'scene' | 'compare'

export function CampaignCanvas({
  finalSrc,
  sceneSrc,
  ratio,
  anchor,
  downloadName,
  onZoom,
  className,
}: {
  finalSrc: string | null
  sceneSrc: string | null
  ratio: string | null | undefined
  anchor: { x: number; y: number; width: number; height: number } | null
  downloadName: string
  onZoom: (src: string, title: string) => void
  className?: string
}) {
  const hasBoth = Boolean(finalSrc && sceneSrc && finalSrc !== sceneSrc)
  const [view, setView] = useState<View>(finalSrc ? 'final' : 'scene')
  const [showAnchor, setShowAnchor] = useState(false)
  const [wipe, setWipe] = useState(50)
  const plate = useRef<HTMLDivElement>(null)
  const dragging = useRef(false)

  const moveWipe = useCallback((clientX: number) => {
    const box = plate.current?.getBoundingClientRect()
    if (!box) return
    setWipe(Math.max(0, Math.min(100, ((clientX - box.left) / box.width) * 100)))
  }, [])

  const shown = view === 'scene' ? sceneSrc : finalSrc
  const effectiveView: View = view === 'compare' && !hasBoth ? 'final' : view

  return (
    <div className={cn('overflow-hidden rounded-2xl border border-line bg-surface shadow-card', className)}>
      {/* ------------------------------------------------------------ toolbar */}
      <div className="flex flex-wrap items-center gap-3 border-b border-line px-4 py-3">
        <SegmentedControl
          size="sm"
          value={effectiveView}
          onChange={setView}
          options={[
            { value: 'final', label: 'Final' },
            { value: 'scene', label: 'Layout' },
            ...(hasBoth ? [{ value: 'compare' as View, label: 'Compare' }] : []),
          ]}
        />

        {anchor && effectiveView !== 'scene' && (
          <Switch checked={showAnchor} onChange={setShowAnchor} label="Packshot slot" />
        )}

        <div className="ml-auto flex items-center gap-1.5">
          {shown && (
            <>
              <button
                type="button"
                onClick={() => onZoom(shown, effectiveView === 'scene' ? 'Generated layout' : 'Final campaign visual')}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg px-2.5 text-xs font-semibold text-fg-muted transition-colors hover:bg-surface-3 hover:text-fg"
              >
                <Maximize2 className="size-3.5" aria-hidden />
                Full screen
              </button>
              <a
                href={shown}
                download={downloadName}
                className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-primary px-3 text-xs font-semibold text-white shadow-card transition-colors hover:bg-primary-hover"
              >
                <Download className="size-3.5" aria-hidden />
                Download PNG
              </a>
            </>
          )}
        </div>
      </div>

      {/* -------------------------------------------------------------- plate */}
      <div className="studio-mount p-4 sm:p-6">
        <div className="mx-auto max-w-[min(100%,46rem)]">
          <AspectBox
            ratio={ratio}
            className="rounded-xl ring-1 ring-white/10 shadow-pop"
          >
            <div
              ref={plate}
              className="absolute inset-0 select-none"
              onPointerDown={(event) => {
                if (effectiveView !== 'compare') return
                dragging.current = true
                moveWipe(event.clientX)
              }}
              onPointerMove={(event) => {
                if (effectiveView === 'compare' && dragging.current) moveWipe(event.clientX)
              }}
              onPointerUp={() => {
                dragging.current = false
              }}
              onPointerLeave={() => {
                dragging.current = false
              }}
            >
              {/* Bottom layer in compare mode is the bare layout; the composite is wiped
                  over it, so dragging left reveals what the model actually rendered. */}
              {effectiveView === 'compare' && sceneSrc && (
                <AssetImage
                  src={sceneSrc}
                  alt="Generated layout with the product area reserved"
                  className="absolute inset-0 size-full object-contain"
                  draggable={false}
                />
              )}
              {shown && (
                <AssetImage
                  src={shown}
                  alt={
                    effectiveView === 'scene'
                      ? 'Generated layout with the product area reserved'
                      : 'Final campaign visual with the real packshot composited in'
                  }
                  className="absolute inset-0 size-full object-contain"
                  draggable={false}
                  style={
                    effectiveView === 'compare'
                      ? { clipPath: `inset(0 0 0 ${wipe}%)` }
                      : undefined
                  }
                />
              )}

              {effectiveView === 'compare' && (
                <>
                  <span
                    className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/90 shadow-[0_0_12px_rgba(0,0,0,0.6)]"
                    style={{ left: `${wipe}%` }}
                  />
                  <span
                    className="pointer-events-none absolute grid size-8 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-white/95 text-studio shadow-pop"
                    style={{ left: `${wipe}%`, top: '50%' }}
                  >
                    <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="m9 7-5 5 5 5M15 7l5 5-5 5" />
                    </svg>
                  </span>
                  <span className="pointer-events-none absolute bottom-2 left-2 rounded-md bg-black/55 px-2 py-0.5 text-[10px] font-bold tracking-wide text-white uppercase">
                    Layout
                  </span>
                  <span className="pointer-events-none absolute right-2 bottom-2 rounded-md bg-black/55 px-2 py-0.5 text-[10px] font-bold tracking-wide text-white uppercase">
                    Composited
                  </span>
                </>
              )}

              {showAnchor && anchor && effectiveView !== 'scene' && (
                <span
                  className="pointer-events-none absolute rounded-sm border-2 border-dashed border-accent-400 bg-accent-500/10"
                  style={{
                    left: `${anchor.x * 100}%`,
                    top: `${anchor.y * 100}%`,
                    width: `${anchor.width * 100}%`,
                    height: `${anchor.height * 100}%`,
                  }}
                >
                  <span className="absolute -top-6 left-0 inline-flex items-center gap-1 rounded-md bg-accent-500 px-1.5 py-0.5 text-[10px] font-bold whitespace-nowrap text-white">
                    <Crosshair className="size-3" aria-hidden />
                    packshot slot
                  </span>
                </span>
              )}
            </div>
          </AspectBox>

          <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
            <Badge
              className="border-0 bg-white/10 text-studio-fg-muted ring-white/15"
              title={formatSpec(ratio).label}
            >
              {ratio ?? DEFAULT_FORMAT}
              <span className="font-mono opacity-70">{formatSpec(ratio).size}</span>
            </Badge>
            <span className="text-[11px] text-studio-fg-muted">
              {effectiveView === 'scene'
                ? 'Stage 7 — layout as rendered, product area reserved'
                : effectiveView === 'compare'
                  ? 'Drag to wipe between the rendered layout and the finished composite'
                  : 'Stage 8 — the real packshot composited at full quality'}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
