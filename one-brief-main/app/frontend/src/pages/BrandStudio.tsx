/**
 * Stages 4, 5 and the stage-8 supply side.
 *
 * The reference library (stage 4) and Brand DNA (stage 5) stay side by side on purpose: the
 * whole point of the split is that references may vary while DNA stays fixed, and seeing them
 * together makes that visible.
 */

import {
  AlertTriangle,
  Check,
  Fingerprint,
  ImageOff,
  Lock,
  LockOpen,
  Package,
  Search,
  SquarePen,
  Trash2,
  Upload,
  Wand2,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import {
  Alert,
  AspectBox,
  AssetImage,
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
  DefinitionList,
  Dropzone,
  EmptyState,
  Field,
  Input,
  Label,
  Lightbox,
  Modal,
  SectionLabel,
  Skeleton,
  Spinner,
  Textarea,
} from '@/components/ui'
import { usePolling } from '@/hooks/usePolling'
import { api, assetUrl, type BrandDNA, type Product, type ReferenceAsset } from '@/lib/api'
import { useToast } from '@/lib/toast'
import { cn } from '@/lib/utils'

const TECHNIQUE_FIELDS = [
  ['Layout archetype', 'layout_archetype'],
  ['Visual hierarchy', 'visual_hierarchy'],
  ['Background treatment', 'background_treatment'],
  ['Colour roles', 'colour_role_distribution'],
  ['Typography', 'typographic_treatment'],
  ['Headline treatment', 'headline_treatment'],
  ['Product placement', 'product_placement'],
  ['Discount / badge', 'discount_badge_handling'],
  ['Price lockup', 'price_lockup'],
  ['Dates & legal', 'date_and_legal'],
  ['Footer', 'footer_treatment'],
  ['Copy density', 'copy_density'],
] as const

const DNA_FIELDS = [
  ['Palette', 'palette'],
  ['Background system', 'background_system'],
  ['Logo lockups', 'logo_lockups'],
  ['Logo usage', 'logo_usage'],
  ['Clear space', 'clear_space'],
  ['Type system', 'type_system'],
  ['Headline system', 'headline_system'],
  ['Price lockup rules', 'price_lockup_rules'],
  ['Loyalty badge', 'loyalty_badge'],
  ['Mandatory footer', 'mandatory_footer'],
  ['Recurring devices', 'recurring_visual_devices'],
  ['Tone of voice', 'tone_of_voice'],
  ['Language', 'language'],
] as const

/**
 * The palette as swatches, read out of the hex codes in the extracted description.
 *
 * Brand DNA's palette arrives as prose because that is how the vision model reports it; a
 * brand team checking whether the extraction got their blue right should not have to read
 * hex codes out of a sentence.
 */
function PaletteStrip({ palette }: { palette: string | null }) {
  const hexes = [...new Set(palette?.match(/#(?:[0-9a-f]{3}|[0-9a-f]{6})\b/gi) ?? [])].slice(0, 8)
  if (hexes.length === 0) return null

  return (
    <div className="flex flex-wrap gap-1.5">
      {hexes.map((hex) => (
        <span key={hex} className="flex items-center gap-1.5 rounded-lg border border-line bg-surface py-1 pr-2 pl-1">
          <span
            className="size-5 rounded-md ring-1 ring-line-strong/60 ring-inset"
            style={{ backgroundColor: hex }}
          />
          <span className="font-mono text-[10px] font-semibold text-fg-muted uppercase">{hex}</span>
        </span>
      ))}
    </div>
  )
}

/** Provenance of a packshot, in one chip. The three sources are not interchangeable. */
function SourceChip({ product }: { product: Product }) {
  if (product.packshot_is_photograph === false)
    return (
      <Badge tone="danger">
        <AlertTriangle className="size-3" aria-hidden />
        generated
      </Badge>
    )
  if (product.packshot_source === 'carrefour_promotions')
    return (
      <Badge tone="success">
        <Check className="size-3" aria-hidden />
        official
      </Badge>
    )
  if (product.packshot_source === 'web_search') return <Badge tone="warning">from the web</Badge>
  return <Badge tone="outline">uploaded</Badge>
}

export function BrandStudio({ brandId, onChange }: { brandId: string; onChange: () => void }) {
  const toast = useToast()

  const [references, setReferences] = useState<ReferenceAsset[]>([])
  const [dna, setDna] = useState<BrandDNA | null>(null)
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [uploading, setUploading] = useState(false)

  const [detail, setDetail] = useState<ReferenceAsset | null>(null)
  const [editingRef, setEditingRef] = useState<ReferenceAsset | null>(null)
  const [refPatch, setRefPatch] = useState<Partial<ReferenceAsset>>({})
  const [savingRef, setSavingRef] = useState(false)

  const [editingDna, setEditingDna] = useState(false)
  const [dnaPatch, setDnaPatch] = useState<Partial<BrandDNA>>({})
  const [savingDna, setSavingDna] = useState(false)

  const [lightbox, setLightbox] = useState<{ src: string; title?: string } | null>(null)
  const [productName, setProductName] = useState('')
  const [sourcing, setSourcing] = useState(false)

  const analyzing = references.some((r) => !r.analyzed && !r.error)

  const loadAll = useCallback(async () => {
    const [refs, prods] = await Promise.all([api.listReferences(brandId), api.listProducts(brandId)])
    setReferences(refs)
    setProducts(prods)
    try {
      setDna(await api.getBrandDNA(brandId))
    } catch {
      setDna(null) // No DNA until the first reference is analyzed.
    }
    setLoading(false)
  }, [brandId])

  useEffect(() => {
    void loadAll().catch((e) => {
      setError(e instanceof Error ? e.message : String(e))
      setLoading(false)
    })
  }, [loadAll])

  // Stages 4 and 5 run in the background — poll until every upload is analyzed.
  usePolling({
    active: analyzing,
    intervalMs: 1500,
    fetcher: () => api.listReferences(brandId),
    onData: (refs) => {
      setReferences(refs)
      if (refs.every((r) => r.analyzed || r.error)) {
        void api.getBrandDNA(brandId).then(setDna).catch(() => {})
        onChange()
      }
    },
    done: (refs) => refs.every((r) => r.analyzed || r.error),
  })

  const guard = async (label: string, action: () => Promise<void>) => {
    setError(null)
    try {
      await action()
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e)
      setError(message)
      toast('danger', `${label} failed`)
    }
  }

  const uploadReferences = (files: File[]) =>
    guard('Upload', async () => {
      setUploading(true)
      try {
        await api.uploadReferences(brandId, files)
        setReferences(await api.listReferences(brandId))
        toast('success', `${files.length} reference${files.length === 1 ? '' : 's'} uploaded — analysing`)
      } finally {
        setUploading(false)
      }
    })

  const uploadLogo = (files: File[]) =>
    guard('Logo upload', async () => {
      setDna(await api.uploadLogo(brandId, files[0]))
      toast('success', 'Brand logo updated')
    })

  const uploadPackshot = (files: File[]) =>
    guard('Packshot upload', async () => {
      await api.createProduct(brandId, productName.trim(), files[0])
      setProductName('')
      setProducts(await api.listProducts(brandId))
      onChange()
      toast('success', 'Packshot stored and keyed')
    })

  const findPackshot = () =>
    guard('Packshot lookup', async () => {
      setSourcing(true)
      try {
        const product = await api.sourceProduct(brandId, productName.trim())
        setProductName('')
        setProducts(await api.listProducts(brandId))
        onChange()
        toast(
          product.packshot_is_photograph === false ? 'danger' : 'success',
          product.packshot_source === 'carrefour_promotions'
            ? 'Found the official Carrefour packshot, with its current price'
            : product.packshot_is_photograph === false
              ? 'Only a generated image could be found — not a photograph of this product'
              : 'Found a photograph on the web — rights unverified',
        )
      } finally {
        setSourcing(false)
      }
    })

  const saveTechnique = () =>
    guard('Save', async () => {
      if (!editingRef) return
      setSavingRef(true)
      try {
        await api.updateReference(brandId, editingRef.id, refPatch)
        setReferences(await api.listReferences(brandId))
        setEditingRef(null)
        setDetail(null)
        toast('success', 'Technique saved and re-embedded')
      } finally {
        setSavingRef(false)
      }
    })

  const saveDna = () =>
    guard('Save', async () => {
      setSavingDna(true)
      try {
        setDna(await api.setBrandDNA(brandId, dnaPatch))
        setEditingDna(false)
        toast('success', 'Brand DNA updated')
      } finally {
        setSavingDna(false)
      }
    })

  const openTechniqueEditor = (ref: ReferenceAsset) => {
    setEditingRef(ref)
    setRefPatch(
      Object.fromEntries([
        ...TECHNIQUE_FIELDS.map(([, key]) => [key, ref[key]]),
        ['format', ref.format],
        ['channel', ref.channel],
      ]),
    )
  }

  return (
    <div className="space-y-5">
      {error && (
        <Alert tone="danger" title="Something went wrong">
          {error}
        </Alert>
      )}

      <Lightbox
        isOpen={Boolean(lightbox)}
        onClose={() => setLightbox(null)}
        src={lightbox?.src ?? ''}
        title={lightbox?.title}
      />

      {/* ------------------------------------------- reference detail sheet */}
      <Modal
        isOpen={Boolean(detail)}
        onClose={() => setDetail(null)}
        title={detail?.filename ?? 'Reference visual'}
        description="The structural technique behind this visual — what future artwork is allowed to vary."
        maxWidth="max-w-4xl"
      >
        {detail && (
          <div className="grid gap-5 sm:grid-cols-[14rem_minmax(0,1fr)]">
            <div className="space-y-3">
              <button
                type="button"
                onClick={() =>
                  setLightbox({ src: assetUrl(detail.image_asset_id), title: detail.filename ?? undefined })
                }
                className="studio-mount block w-full overflow-hidden rounded-xl p-2 ring-1 ring-line"
              >
                <AspectBox ratio={detail.format}>
                  <AssetImage
                    src={assetUrl(detail.image_asset_id)}
                    alt=""
                    className="absolute inset-0 size-full object-contain"
                  />
                </AspectBox>
              </button>
              <div className="flex flex-wrap gap-1.5">
                {detail.format && <Badge tone="outline">{detail.format}</Badge>}
                {detail.channel && <Badge tone="outline">{detail.channel}</Badge>}
              </div>
              <div className="flex flex-col gap-2">
                <Button size="sm" variant="secondary" onClick={() => openTechniqueEditor(detail)}>
                  <SquarePen className="size-3.5" aria-hidden />
                  Edit technique
                </Button>
                <Button
                  size="sm"
                  variant="danger"
                  onClick={() =>
                    void guard('Delete', async () => {
                      await api.deleteReference(brandId, detail.id)
                      setDetail(null)
                      setReferences(await api.listReferences(brandId))
                      onChange()
                      toast('success', 'Reference removed')
                    })
                  }
                >
                  <Trash2 className="size-3.5" aria-hidden />
                  Remove asset
                </Button>
              </div>
            </div>

            <div>
              {detail.error ? (
                <Alert tone="danger" title="Analysis failed">
                  {detail.error}
                </Alert>
              ) : (
                <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
                  {TECHNIQUE_FIELDS.map(([label, key]) => (
                    <Field key={key} label={label} value={detail[key]} />
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>

      {/* ---------------------------------------------- edit technique modal */}
      <Modal
        isOpen={Boolean(editingRef)}
        onClose={() => setEditingRef(null)}
        title="Edit structural technique"
        description="Saving re-embeds the asset, so the matching engine ranks on your corrected values."
        maxWidth="max-w-3xl"
      >
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            {TECHNIQUE_FIELDS.map(([label, key]) => (
              <div key={key}>
                <Label htmlFor={`edit-ref-${key}`}>{label}</Label>
                <Textarea
                  id={`edit-ref-${key}`}
                  rows={2}
                  value={(refPatch[key] as string) ?? ''}
                  onChange={(e) => setRefPatch({ ...refPatch, [key]: e.target.value })}
                />
              </div>
            ))}
            <div>
              <Label htmlFor="edit-ref-format">Format (aspect ratio)</Label>
              <Input
                id="edit-ref-format"
                value={refPatch.format ?? ''}
                placeholder="e.g. 1:1, 9:16"
                onChange={(e) => setRefPatch({ ...refPatch, format: e.target.value })}
              />
            </div>
            <div>
              <Label htmlFor="edit-ref-channel">Channel</Label>
              <Input
                id="edit-ref-channel"
                value={refPatch.channel ?? ''}
                placeholder="e.g. Meta feed, in-store screen"
                onChange={(e) => setRefPatch({ ...refPatch, channel: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-3 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => setEditingRef(null)}>
              Cancel
            </Button>
            <Button loading={savingRef} onClick={() => void saveTechnique()}>
              Save & re-embed
            </Button>
          </div>
        </div>
      </Modal>

      {/* --------------------------------------------------- edit DNA modal */}
      <Modal
        isOpen={editingDna}
        onClose={() => setEditingDna(false)}
        title="Edit Brand DNA constants"
        description="Lock the constants afterwards to stop background extraction overwriting reviewed values."
        maxWidth="max-w-3xl"
      >
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            {DNA_FIELDS.map(([label, key]) => (
              <div key={key}>
                <Label htmlFor={`edit-dna-${key}`}>{label}</Label>
                <Textarea
                  id={`edit-dna-${key}`}
                  rows={2}
                  value={(dnaPatch[key] as string) ?? ''}
                  onChange={(e) => setDnaPatch({ ...dnaPatch, [key]: e.target.value })}
                />
              </div>
            ))}
          </div>
          <div className="flex justify-end gap-3 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => setEditingDna(false)}>
              Cancel
            </Button>
            <Button loading={savingDna} onClick={() => void saveDna()}>
              Save Brand DNA
            </Button>
          </div>
        </div>
      </Modal>

      {/* Brand DNA is far taller than either card in the left column, so it takes its own
          column across both rows rather than leaving a well of whitespace beside it.
          items-start keeps the short cards from stretching to match it. */}
      <div className="grid items-start gap-5 xl:grid-cols-[1.35fr_1fr]">
        {/* Left column: the two short cards, stacked, so the tall Brand DNA column
            beside them does not leave a page-height of whitespace under them. */}
        <div className="space-y-5">
          {/* -------------------------------------------- Stage 4: references */}
          <Card>
            <CardHeader className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Badge tone="brand">Stage 4</Badge>
                  Reference library
                </CardTitle>
                <CardDescription>
                  Past campaigns and approved assets. Each upload is analysed for the structural
                  technique behind it — what future visuals are allowed to vary.
                </CardDescription>
              </div>
              <div className="flex items-center gap-2">
                {analyzing && <Spinner label="analysing" />}
                <Badge tone="outline">{references.filter((r) => r.analyzed).length} analysed</Badge>
              </div>
            </CardHeader>

            <CardContent className="space-y-4">
              <Dropzone
                multiple
                busy={uploading}
                icon={<Upload className="size-5" aria-hidden />}
                label="Drop campaign references here, or click to browse"
                hint="PNG, JPG or WebP · several at once"
                disabled={uploading}
                onFilesSelected={(files) => void uploadReferences(files)}
              />

              {loading ? (
                <div className="grid gap-3 sm:grid-cols-3">
                  {[0, 1, 2].map((n) => (
                    <Skeleton key={n} className="aspect-square w-full rounded-xl" />
                  ))}
                </div>
              ) : references.length === 0 ? (
                <EmptyState icon={<ImageOff className="size-5" aria-hidden />} title="No reference visuals yet">
                  Upload previous campaigns to give the matching engine something to build from.
                </EmptyState>
              ) : (
                <ul className="grid gap-3 sm:grid-cols-3">
                  {references.map((ref) => (
                    <li key={ref.id}>
                      <button
                        type="button"
                        onClick={() => setDetail(ref)}
                        className="group block w-full overflow-hidden rounded-xl border border-line bg-surface text-left transition-all hover:border-primary-ring hover:shadow-raised"
                      >
                        <div className="studio-mount relative p-1.5">
                          <AspectBox ratio={ref.format} className="rounded-lg">
                            <AssetImage
                              src={assetUrl(ref.image_asset_id)}
                              alt={ref.filename ?? 'reference visual'}
                              className="absolute inset-0 size-full object-contain transition-transform group-hover:scale-[1.03]"
                            />
                          </AspectBox>
                          {!ref.analyzed && !ref.error && (
                            <span className="absolute inset-1.5 grid place-items-center rounded-lg bg-studio/70 backdrop-blur-[1px]">
                              <Spinner className="text-white" />
                            </span>
                          )}
                        </div>
                        <div className="space-y-1.5 px-2.5 py-2">
                          <p className="truncate text-xs font-bold text-fg">
                            {ref.filename ?? ref.id.slice(0, 8)}
                          </p>
                          <p className="truncate text-[11px] text-fg-muted">
                            {ref.layout_archetype ?? '—'}
                          </p>
                          <div className="flex flex-wrap items-center gap-1">
                            {ref.error ? (
                              <Badge tone="danger">failed</Badge>
                            ) : ref.analyzed ? (
                              <Badge tone="success">analysed</Badge>
                            ) : (
                              <Badge tone="warning">analysing</Badge>
                            )}
                            {ref.format && <Badge tone="outline">{ref.format}</Badge>}
                          </div>
                        </div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          {/* ----------------------------------------- Stage 8: real packshots */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Badge tone="brand">Stage 8</Badge>
                Product packshots
              </CardTitle>
              <CardDescription>
                Real product photography at full quality. These pixels are composited into the
                finished visual — never regenerated.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {products.length === 0 ? (
                <EmptyState icon={<Package className="size-5" aria-hidden />} title="No packshots yet">
                  Without a packshot, composition returns the scene with its product area empty.
                </EmptyState>
              ) : (
                <ul className="grid gap-2.5 sm:grid-cols-2">
                  {products.map((product) => (
                    <li
                      key={product.id}
                      className="flex items-center gap-3 rounded-xl border border-line bg-surface-2/60 p-2.5"
                    >
                      <button
                        type="button"
                        onClick={() =>
                          setLightbox({ src: assetUrl(product.packshot_asset_id), title: product.name })
                        }
                        className="relative size-13 shrink-0 rounded-lg bg-white p-1 ring-1 ring-line transition-transform hover:scale-105"
                        title="View full resolution"
                      >
                        <AssetImage
                          src={assetUrl(product.packshot_asset_id)}
                          alt={product.name}
                          label="missing"
                          className="absolute inset-1 size-11 object-contain"
                        />
                      </button>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-[13px] font-bold text-fg" title={product.name}>
                          {product.name}
                        </p>
                        <div className="mt-1 flex flex-wrap items-center gap-1.5">
                          <SourceChip product={product} />
                          {product.promotion?.price != null && (
                            <Badge tone="outline" title="From the Carrefour promotions feed">
                              {product.promotion.price} {product.promotion.currency ?? 'lei'}
                            </Badge>
                          )}
                        </div>
                      </div>
                      <Button
                        size="icon"
                        variant="ghost"
                        aria-label={`Remove ${product.name}`}
                        className="text-fg-subtle hover:text-bad"
                        onClick={() =>
                          void guard('Delete', async () => {
                            await api.deleteProduct(product.id)
                            setProducts(await api.listProducts(brandId))
                            onChange()
                          })
                        }
                      >
                        <Trash2 className="size-4" aria-hidden />
                      </Button>
                    </li>
                  ))}
                </ul>
              )}

              <div className="space-y-3 border-t border-line pt-4">
                <div>
                  <Label htmlFor="packshot-name">Product name</Label>
                  <Input
                    id="packshot-name"
                    value={productName}
                    placeholder="e.g. Ceafă de porc iberic Wau 100g"
                    onChange={(e) => setProductName(e.target.value)}
                  />
                </div>

                {/* The app can find the packshot itself, and a hit on the retailer's own feed
                    brings the current price and validity window with it — which is strictly
                    better source material than a crop out of a finished ad. */}
                <div className="flex items-center gap-2 rounded-xl border border-line bg-primary-soft/60 p-3">
                  <Wand2 className="size-4 shrink-0 text-primary" aria-hidden />
                  <p className="min-w-0 flex-1 text-xs leading-relaxed text-fg-muted">
                    Let the studio find it: the Carrefour promotions feed first — which also
                    returns the current price and validity — then the open web.
                  </p>
                  <Button
                    size="sm"
                    loading={sourcing}
                    disabled={!productName.trim()}
                    onClick={() => void findPackshot()}
                  >
                    <Search className="size-3.5" aria-hidden />
                    Find it
                  </Button>
                </div>

                <Dropzone
                  accept="image/png,image/jpeg,image/webp"
                  label={
                    productName.trim()
                      ? `Upload a packshot for "${productName.trim()}"`
                      : 'Name the product first'
                  }
                  hint="Stored at full resolution, with its background keyed out"
                  disabled={!productName.trim()}
                  onFilesSelected={(files) => void uploadPackshot(files)}
                  className={cn(!productName.trim() && 'opacity-60')}
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* ------------------------------------------- Stage 5: Brand DNA */}
        <div>
          <Card>
            <CardHeader className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Badge tone="brand">Stage 5</Badge>
                  Brand DNA
                </CardTitle>
                <CardDescription>
                  Constants pulled from the same uploads. These stay fixed across every generated
                  visual.
                </CardDescription>
              </div>
              {dna && (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setEditingDna(true)
                    setDnaPatch(Object.fromEntries(DNA_FIELDS.map(([, key]) => [key, dna[key]])))
                  }}
                >
                  <SquarePen className="size-3.5" aria-hidden />
                  Edit
                </Button>
              )}
            </CardHeader>
            <CardContent className="space-y-4">
              {!dna ? (
                <EmptyState icon={<Fingerprint className="size-5" aria-hidden />} title="No Brand DNA yet">
                  Upload reference visuals and the brand's constants get extracted automatically.
                </EmptyState>
              ) : (
                <>
                  <div className="flex flex-wrap items-center gap-2 border-b border-line pb-3">
                    <Badge tone="brand">v{dna.version}</Badge>
                    <span className="text-xs text-fg-muted">
                      from {dna.source_asset_count} asset{dna.source_asset_count === 1 ? '' : 's'}
                    </span>
                    {dna.locked ? (
                      <Badge tone="success" title="Extraction will not overwrite these values">
                        <Lock className="size-3" aria-hidden />
                        locked
                      </Badge>
                    ) : (
                      <Badge tone="warning" title="Re-extraction may overwrite these values">
                        <LockOpen className="size-3" aria-hidden />
                        unlocked
                      </Badge>
                    )}
                  </div>

                  {dna.palette && (
                    <div>
                      <SectionLabel className="mb-2">Palette</SectionLabel>
                      <PaletteStrip palette={dna.palette} />
                      <p className="mt-2 text-sm leading-relaxed text-fg-muted">{dna.palette}</p>
                    </div>
                  )}

                  {/* Palette is rendered above as swatches, so it is not repeated as a row. */}
                  <DefinitionList
                    rows={DNA_FIELDS.filter(([, key]) => key !== 'palette' && dna[key]).map(
                      ([label, key]) => [label, dna[key] as string],
                    )}
                  />
                </>
              )}

              <div className="border-t border-line pt-4">
                <SectionLabel className="mb-1">Brand logo</SectionLabel>
                <p className="mb-3 text-xs leading-relaxed text-fg-muted">
                  Passed to the composition model as a reference so it renders exactly, rather than
                  being approximated.
                </p>
                <div className="flex items-center gap-3">
                  {dna?.logo_asset_id && (
                    <button
                      type="button"
                      onClick={() => setLightbox({ src: assetUrl(dna.logo_asset_id!), title: 'Brand logo' })}
                      className="shrink-0 rounded-xl bg-white px-3 py-2 ring-1 ring-line transition-transform hover:scale-105"
                      title="View full size"
                    >
                      <img
                        src={assetUrl(dna.logo_asset_id)}
                        alt="brand logo"
                        className="h-8 w-auto max-w-32 object-contain"
                      />
                    </button>
                  )}
                  <Dropzone
                    className="flex-1 px-4 py-4"
                    label={dna?.logo_asset_id ? 'Replace logo' : 'Upload logo'}
                    hint="PNG with transparency reads best"
                    onFilesSelected={(files) => void uploadLogo(files)}
                  />
                </div>
              </div>
            </CardContent>
            {dna && (
              <CardFooter className="flex-wrap justify-between gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={dna.locked}
                  title={dna.locked ? 'Unlock first — locked DNA is not overwritten by extraction' : undefined}
                  onClick={() =>
                    void guard('Re-derive', async () => {
                      await api.refreshBrandDNA(brandId)
                      toast('info', 'Re-deriving Brand DNA from the uploads…')
                      window.setTimeout(
                        () => void api.getBrandDNA(brandId).then(setDna).catch(() => {}),
                        2500,
                      )
                    })
                  }
                >
                  Re-derive from uploads
                </Button>
                <Button
                  size="sm"
                  variant={dna.locked ? 'secondary' : 'primary'}
                  onClick={() =>
                    void guard('Lock', async () => {
                      const updated = await api.setBrandDNA(brandId, { locked: !dna.locked })
                      setDna(updated)
                      toast('success', updated.locked ? 'Brand DNA locked' : 'Brand DNA unlocked')
                    })
                  }
                >
                  {dna.locked ? (
                    <>
                      <LockOpen className="size-3.5" aria-hidden />
                      Unlock
                    </>
                  ) : (
                    <>
                      <Lock className="size-3.5" aria-hidden />
                      Lock constants
                    </>
                  )}
                </Button>
              </CardFooter>
            )}
          </Card>
        </div>

      </div>
    </div>
  )
}
