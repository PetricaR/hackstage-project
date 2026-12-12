/**
 * Everything the studio has generated, as a gallery.
 *
 * Two things it has to get right that a table of rows cannot: show each visual at the aspect
 * ratio it was briefed at (a 9:16 story cropped into a 16:9 tile loses its headline), and
 * open the brief behind it — which is what the URL-owned workspace route is for.
 */

import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Filter,
  Images,
  Loader2,
  Maximize2,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Alert,
  AspectBox,
  AssetImage,
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  Lightbox,
  Modal,
  Select,
  Skeleton,
} from '@/components/ui'
import { api, assetUrl, type Brief, type GeneratedVisual } from '@/lib/api'
import { navigate } from '@/lib/router'
import { useToast } from '@/lib/toast'
import { cn } from '@/lib/utils'

interface Item {
  brief: Brief
  visual: GeneratedVisual | null
}

const STATUS_TONE: Record<string, 'success' | 'warning' | 'danger' | 'brand'> = {
  composed: 'success',
  composing: 'warning',
  failed: 'danger',
}

/** A campaign's working title: what it is selling, falling back to the brief itself. */
function titleFor(brief: Brief): string {
  const products = brief.extraction?.products?.filter(Boolean) ?? []
  if (products.length) return products.join(', ')
  return brief.raw_text.split(/[.\n]/)[0].slice(0, 70) || 'Untitled campaign'
}

export function Campaigns({ brandId }: { brandId: string }) {
  const [items, setItems] = useState<Item[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')
  const [lightbox, setLightbox] = useState<{ src: string; title: string; name: string } | null>(null)
  // The campaign the marketer has asked to delete, held until they confirm. Deleting takes
  // the rendered artwork with it and there is no undo, so it is never one click.
  const [pendingDelete, setPendingDelete] = useState<Item | null>(null)
  const [deleting, setDeleting] = useState(false)
  const toast = useToast()

  const load = useCallback(async () => {
    if (!brandId) return
    setLoading(true)
    setError(null)
    try {
      const briefs = await api.listBriefs(brandId)
      setItems(
        await Promise.all(
          briefs.map(async (brief) => ({
            brief,
            visual: await api.getVisual(brief.id).catch(() => null),
          })),
        ),
      )
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }, [brandId])

  useEffect(() => {
    void load()
  }, [load])

  const confirmDelete = async () => {
    if (!pendingDelete) return
    const { brief } = pendingDelete
    setDeleting(true)
    setError(null)
    try {
      await api.deleteBrief(brief.id)
      // Dropped from the list here rather than by reloading it: a reload re-fetches every
      // campaign's visual one request at a time, and the row is already known to be gone.
      setItems((current) => current.filter((item) => item.brief.id !== brief.id))
      setPendingDelete(null)
      toast('success', `Deleted “${titleFor(brief)}”`)
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e)
      setError(message)
      toast('danger', 'Delete failed')
    } finally {
      setDeleting(false)
    }
  }

  const stats = useMemo(() => {
    const composed = items.filter(({ brief }) => brief.status === 'composed')
    return {
      total: items.length,
      shippable: composed.filter(({ visual }) => visual && !visual.error).length,
      flagged: items.filter(
        ({ brief, visual }) => brief.status === 'failed' || Boolean(visual?.error),
      ).length,
    }
  }, [items])

  const filtered = items.filter(({ brief }) => {
    const needle = query.trim().toLowerCase()
    const matchesQuery =
      !needle ||
      brief.raw_text.toLowerCase().includes(needle) ||
      brief.id.toLowerCase().includes(needle) ||
      (brief.extraction?.products ?? []).some((p) => p.toLowerCase().includes(needle))
    return matchesQuery && (status === 'all' || brief.status === status)
  })

  const count = (value: string) => items.filter((i) => i.brief.status === value).length

  return (
    <div className="space-y-5">
      <Lightbox
        isOpen={Boolean(lightbox)}
        onClose={() => setLightbox(null)}
        src={lightbox?.src ?? ''}
        title={lightbox?.title}
        downloadName={lightbox?.name}
      />

      {/* ------------------------------------------------------- delete campaign */}
      <Modal
        isOpen={Boolean(pendingDelete)}
        onClose={() => !deleting && setPendingDelete(null)}
        title="Delete this campaign?"
        description="The brief, its copy deck and its rendered artwork are removed for good."
        maxWidth="max-w-lg"
      >
        {pendingDelete && (
          <div className="space-y-4">
            {/* The artwork itself, because a card title is not what anyone recognises a
                campaign by — and deleting the wrong one cannot be undone. */}
            {(pendingDelete.visual?.final_image_asset_id ??
              pendingDelete.visual?.scene_image_asset_id) && (
              <div className="studio-mount rounded-xl p-3">
                <AspectBox
                  ratio={pendingDelete.brief.extraction?.format}
                  className="mx-auto max-w-[16rem] rounded-lg"
                >
                  <AssetImage
                    src={assetUrl(
                      (pendingDelete.visual?.final_image_asset_id ??
                        pendingDelete.visual?.scene_image_asset_id) as string,
                    )}
                    alt={titleFor(pendingDelete.brief)}
                    className="absolute inset-0 size-full object-contain"
                  />
                </AspectBox>
              </div>
            )}

            <div>
              <p className="font-display text-sm font-bold text-fg">
                {titleFor(pendingDelete.brief)}
              </p>
              <p className="mt-1 font-mono text-[10px] text-fg-subtle">
                {pendingDelete.brief.id}
              </p>
            </div>

            <Alert tone="warning" title="This cannot be undone">
              The brand, its reference library and its products are not touched — only this
              campaign and the images it produced.
            </Alert>

            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                disabled={deleting}
                onClick={() => setPendingDelete(null)}
              >
                Keep it
              </Button>
              <Button variant="danger" loading={deleting} onClick={() => void confirmDelete()}>
                <Trash2 className="size-3.5" aria-hidden />
                Delete campaign
              </Button>
            </div>
          </div>
        )}
      </Modal>

      {/* --------------------------------------------------------- stat tiles */}
      <div className="grid gap-3 sm:grid-cols-3">
        {[
          { label: 'Campaign visuals', value: stats.total, icon: Images, tone: 'text-primary' },
          { label: 'Ready to ship', value: stats.shippable, icon: CheckCircle2, tone: 'text-ok' },
          { label: 'Flagged or failed', value: stats.flagged, icon: AlertTriangle, tone: 'text-warn' },
        ].map(({ label, value, icon: Icon, tone }) => (
          <Card key={label} className="flex items-center gap-3.5 px-4 py-3.5">
            <span className={cn('grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2', tone)}>
              <Icon className="size-5" aria-hidden />
            </span>
            <div>
              <p className="font-display text-2xl leading-none font-extrabold text-fg tabular-nums">
                {loading ? '—' : value}
              </p>
              <p className="mt-1 text-xs font-medium text-fg-muted">{label}</p>
            </div>
          </Card>
        ))}
      </div>

      {/* ------------------------------------------------------------ controls */}
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-line bg-surface p-3 shadow-card">
        <div className="relative min-w-[15rem] flex-1">
          <Search className="pointer-events-none absolute top-3 left-3 size-4 text-fg-subtle" aria-hidden />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by brief text, product or id…"
            className="pl-9"
            aria-label="Search campaigns"
          />
        </div>
        <div className="flex items-center gap-2">
          <Filter className="size-4 shrink-0 text-fg-subtle" aria-hidden />
          <Select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Filter by status">
            <option value="all">All statuses ({items.length})</option>
            <option value="composed">Composed ({count('composed')})</option>
            <option value="composing">Composing ({count('composing')})</option>
            <option value="ready">Ready ({count('ready')})</option>
            <option value="needs_input">Needs input ({count('needs_input')})</option>
            <option value="failed">Failed ({count('failed')})</option>
          </Select>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void load()} loading={loading}>
          <RefreshCw className="size-3.5" aria-hidden />
          Refresh
        </Button>
      </div>

      {error && (
        <Alert tone="danger" title="Failed to load campaigns">
          {error}
        </Alert>
      )}

      {/* --------------------------------------------------------------- grid */}
      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((n) => (
            <Skeleton key={n} className="h-72 w-full rounded-2xl" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="size-5" aria-hidden />}
          title={items.length === 0 ? 'No campaign visuals yet' : 'Nothing matches those filters'}
          action={
            items.length === 0 ? (
              <Button onClick={() => navigate({ name: 'brief' })}>Write the first brief</Button>
            ) : (
              <Button
                variant="secondary"
                onClick={() => {
                  setQuery('')
                  setStatus('all')
                }}
              >
                Clear filters
              </Button>
            )
          }
        >
          {items.length === 0
            ? 'Submit a brief and the finished visual, its concept and its copy deck all land here.'
            : 'Try a different search term or status.'}
        </EmptyState>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map(({ brief, visual }) => {
            const src = visual?.final_image_asset_id
              ? assetUrl(visual.final_image_asset_id)
              : visual?.scene_image_asset_id
                ? assetUrl(visual.scene_image_asset_id)
                : null
            const title = titleFor(brief)
            const name = `carrefour-${brief.id.slice(0, 8)}.png`

            return (
              <Card
                key={brief.id}
                className="group flex flex-col overflow-hidden transition-shadow hover:shadow-raised"
              >
                <div className="studio-mount relative border-b border-line p-3">
                  <AspectBox ratio={brief.extraction?.format} className="rounded-lg">
                    {src ? (
                      <AssetImage
                        src={src}
                        alt={title}
                        className="absolute inset-0 size-full object-contain transition-transform duration-300 group-hover:scale-[1.02]"
                      />
                    ) : (
                      <div className="absolute inset-0 grid place-content-center justify-items-center gap-2 text-studio-fg-muted">
                        {brief.status === 'composing' ? (
                          <Loader2 className="size-6 animate-spin" aria-hidden />
                        ) : (
                          <Sparkles className="size-6" aria-hidden />
                        )}
                        <span className="text-[11px] font-semibold">
                          {brief.status === 'composing' ? 'Rendering…' : 'Not rendered yet'}
                        </span>
                      </div>
                    )}
                  </AspectBox>

                  <div className="absolute top-5 left-5 flex items-center gap-1.5">
                    <Badge
                      tone={STATUS_TONE[brief.status] ?? 'brand'}
                      className="capitalize shadow-card"
                    >
                      {brief.status.replace('_', ' ')}
                    </Badge>
                    {visual?.error && (
                      <Badge tone="warning" className="shadow-card" title={visual.error}>
                        <AlertTriangle className="size-3" aria-hidden />
                        review
                      </Badge>
                    )}
                  </div>

                  {src && (
                    <div className="absolute top-5 right-5 flex gap-1.5 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100">
                      <button
                        type="button"
                        onClick={() => setLightbox({ src, title, name })}
                        title="Inspect full screen"
                        className="grid size-8 place-items-center rounded-lg bg-black/55 text-white backdrop-blur transition-colors hover:bg-black/75"
                      >
                        <Maximize2 className="size-3.5" aria-hidden />
                      </button>
                      <a
                        href={src}
                        download={name}
                        title="Download PNG"
                        className="grid size-8 place-items-center rounded-lg bg-black/55 text-white backdrop-blur transition-colors hover:bg-black/75"
                      >
                        <Download className="size-3.5" aria-hidden />
                      </a>
                    </div>
                  )}
                </div>

                <div className="flex flex-1 flex-col gap-3 p-4">
                  <div className="min-w-0">
                    <h3 className="font-display truncate text-sm font-bold text-fg">{title}</h3>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-fg-muted">
                      {brief.raw_text}
                    </p>
                  </div>

                  {/* Extracted channel and mechanic come back as prose as often as as a
                      label, so chips clamp to one line and carry the full value in a title. */}
                  <div className="flex flex-wrap gap-1.5">
                    {brief.extraction?.format && <Badge tone="outline">{brief.extraction.format}</Badge>}
                    {brief.extraction?.channel && (
                      <Badge
                        tone="outline"
                        title={brief.extraction.channel}
                        className="max-w-[13rem] truncate"
                      >
                        <span className="truncate">{brief.extraction.channel}</span>
                      </Badge>
                    )}
                    {brief.extraction?.offer_mechanic && (
                      <Badge
                        tone="danger"
                        title={brief.extraction.offer_mechanic}
                        className="max-w-full truncate"
                      >
                        <span className="truncate">{brief.extraction.offer_mechanic}</span>
                      </Badge>
                    )}
                  </div>

                  <div className="mt-auto flex items-center justify-between gap-2 border-t border-line pt-3">
                    <span className="font-mono text-[10px] text-fg-subtle">
                      {brief.id.slice(0, 8)}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => navigate({ name: 'brief', briefId: brief.id })}
                      >
                        Open in workspace
                      </Button>
                      <Button
                        size="icon"
                        variant="ghost"
                        aria-label={`Delete campaign: ${title}`}
                        title="Delete campaign"
                        className="text-fg-subtle hover:bg-bad-tint hover:text-bad"
                        onClick={() => setPendingDelete({ brief, visual })}
                      >
                        <Trash2 className="size-3.5" aria-hidden />
                      </Button>
                    </div>
                  </div>
                </div>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}
