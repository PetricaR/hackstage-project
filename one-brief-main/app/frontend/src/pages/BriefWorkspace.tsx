/**
 * The brief's journey: input -> refine -> extract -> answer -> match -> compose.
 *
 * Each stage is still its own API call — the marketer has to be able to approve the refined
 * text and resolve open questions before anything is rendered — but the default path chains
 * them into one action. Five clicks with a wait between each was the flow describing itself
 * to the user instead of getting out of the way; the stages are still individually runnable
 * in step-by-step mode, which is also what makes the pipeline demonstrable.
 */

import {
  AlertTriangle,
  ArrowRight,
  Ban,
  Check,
  FileText,
  Image as ImageIcon,
  Layers,
  Loader2,
  Package,
  PenLine,
  Play,
  Plus,
  RefreshCw,
  Sparkles,
  SquarePen,
  Wand2,
  ZoomIn,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { CampaignCanvas } from '@/components/CampaignCanvas'
import { Markdown } from '@/components/Markdown'
import { PipelineProgress, type Stage } from '@/components/PipelineProgress'
import { PromotionsCatalog } from '@/components/PromotionsCatalog'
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
  Disclosure,
  EmptyState,
  Field,
  Input,
  Kbd,
  Label,
  Lightbox,
  Modal,
  ProgressBar,
  ScoreBar,
  SectionLabel,
  SegmentedControl,
  Select,
  Textarea,
} from '@/components/ui'
import { usePolling } from '@/hooks/usePolling'
import { answerSuggestions } from '@/lib/answers'
import { DEFAULT_FORMAT, FORMAT_SPECS, formatSpec } from '@/lib/formats'
import { DEFAULT_ELEMENTS, elementLabel, TECHNIQUE_ELEMENTS } from '@/lib/technique'
import {
  api,
  assetUrl,
  type Brief,
  type ComposeProgress,
  type CopyDeck,
  type GeneratedVisual,
  type Match,
  NO_PACKSHOT,
  type Product,
  type ReferenceAsset,
} from '@/lib/api'
import { navigate } from '@/lib/router'
import { useToast } from '@/lib/toast'
import { cn } from '@/lib/utils'

/** The copy deck as label/value rows, skipping the fields the brief didn't determine. */
function copyDeckRows(deck: CopyDeck): [string, string][] {
  const rows: [string, string | null][] = [
    ['Headline', deck.headline_lines.join(' / ')],
    ['Product', deck.product_descriptor],
    ['Qualifier', deck.product_qualifier],
    ['Discount', deck.discount_figure],
    [deck.price_full_label ?? 'Full price', deck.price_full_value],
    [deck.price_member_label ?? 'Member price', deck.price_member_value],
    ['Unit price', deck.unit_price_line],
    ['Loyalty badge', deck.loyalty_badge_text],
    ['Validity', deck.validity_line],
    ['Price history', deck.legal_line],
    ['Footer', deck.footer_line],
  ]
  return rows.filter((row): row is [string, string] => Boolean(row[1]))
}

/**
 * Where a packshot came from, stated next to the picker.
 *
 * A generated packshot is not a photograph of the product, and the one place that must
 * never be subtle is here — it is the last screen before someone approves artwork that
 * shows a customer what they are buying. So it gets the loud treatment and the others do
 * not.
 */
function PackshotProvenance({ product }: { product: Product }) {
  const generated = product.packshot_is_photograph === false
  const web = product.packshot_source === 'web_search'
  const official = product.packshot_source === 'carrefour_promotions'

  if (!product.packshot_source && !product.packshot_note) return null

  const tone = generated
    ? 'border-bad-line bg-bad-tint text-bad'
    : web
      ? 'border-warn-line bg-warn-tint text-warn'
      : official
        ? 'border-ok-line bg-ok-tint text-ok'
        : 'border-warn-line bg-warn-tint text-warn'

  const label = generated
    ? 'Generated image — not a photograph of this product'
    : web
      ? 'Found on the web — rights unverified'
      : official
        ? 'Official Carrefour packshot'
        : 'Packshot warning'

  return (
    <div className={cn('mt-2 rounded-lg border px-2.5 py-2 text-xs', tone)}>
      <p className="flex items-center gap-1.5 font-bold">
        {generated || web ? (
          <AlertTriangle className="size-3.5 shrink-0" aria-hidden />
        ) : (
          <Check className="size-3.5 shrink-0" aria-hidden />
        )}
        {label}
      </p>
      {product.packshot_note && <p className="mt-1 leading-snug opacity-90">{product.packshot_note}</p>}
      {product.packshot_origin && (
        <a
          href={product.packshot_origin}
          target="_blank"
          rel="noreferrer"
          className="mt-1 inline-block break-all underline opacity-75 hover:opacity-100"
        >
          {product.packshot_origin}
        </a>
      )}
    </div>
  )
}

/**
 * Starting points, in the language and formats this studio actually ships in. The rough
 * English note is kept as one of them on purpose: it is the case the refinement stage exists
 * for, and the fastest way to show what it does.
 */
const PRESETS: { id: string; label: string; hint: string; text: string }[] = [
  {
    id: 'social',
    label: 'Social post',
    hint: '1:1 · RO',
    text:
      'Coacăze roșii, caserolă 125 g, −44% cu Act For Good, valabil 22–28 iulie 2026. ' +
      'Post social 1:1 pentru familii, ton proaspăt de sezon, CTA „Doar în Carrefour".',
  },
  {
    id: 'instore',
    label: 'In-store screen',
    hint: '16:9 · RO',
    text:
      'Cartofi noi românești, sac 5 kg, −21% cu Act For Good, 22–28 iulie 2026. ' +
      'Display digital în magazin, format 16:9, accent pe origine locală și pe preț.',
  },
  {
    id: 'story',
    label: 'Story',
    hint: '9:16 · RO',
    text:
      'Ceafă de porc iberic fără os feliată Wau, 100 g, 9,25 lei → 7,99 lei cu Act For Good. ' +
      'Story 9:16, ton premium, CTA „Descoperă în magazin".',
  },
  {
    id: 'rough',
    label: 'Rough note',
    hint: 'EN · messy',
    text:
      'we need a socail post for the nutella promo next week, 30% off, target families, ' +
      'shop now, fun energetic feel',
  },
]

/** Mirrors `pipeline.COMPOSE_STEPS` — the steps the background job reports against. */
const COMPOSE_STEPS: { key: string; label: string; description: string }[] = [
  {
    key: 'packshot',
    label: 'Sourcing the packshot and developing the concept',
    description: 'Fetch official Carrefour product assets & establish visual creative hook',
  },
  {
    key: 'copy',
    label: 'Writing the copy deck',
    description: 'Typeset headline, offer mechanics, pricing & legal disclosures',
  },
  {
    key: 'scene',
    label: 'Rendering the layout',
    description: 'Generate high-res background scene & lighting staging',
  },
  {
    key: 'anchor',
    label: 'Locating the product slot',
    description: 'Detect 2D/3D surface bounding box for packshot placement',
  },
  {
    key: 'composite',
    label: 'Compositing the packshot',
    description: 'Blend product cutout with depth, shadows & reflections',
  },
  {
    key: 'preflight',
    label: 'Pre-flight checks',
    description: 'Verify visual contrast, brand compliance & text legibility',
  },
]

/**
 * The brief-side stages, carrying their canonical pipeline numbers so the rail agrees with
 * the "Stage N" badges on each card. Stages 4 and 5 (reference library, Brand DNA) are
 * brand-level and live in the brand studio, so they don't appear here.
 */
function stagesFor(
  brief: Brief | null,
  matches: Match[],
  visual: GeneratedVisual | null,
  running: string | null,
): Stage[] {
  const s = brief?.status
  const has = (...states: string[]) => (s ? states.includes(s) : false)
  const isFailed = visual?.status === 'failed'
  const composing = visual?.status === 'composing'
  // Read off the extraction rather than the status: a brief can be matched or composed with
  // questions still open, and the rail must not report them as resolved because the state
  // machine has moved on.
  const unanswered = brief?.extraction?.open_questions?.length ?? 0

  return [
    { n: 1, label: 'Brief', state: brief ? 'done' : 'active' },
    {
      n: 2,
      label: 'Refinement',
      state: running === 'refine' ? 'running' : !brief ? 'todo' : has('draft') ? 'active' : 'done',
    },
    {
      n: 3,
      label: 'Extraction',
      state:
        running === 'extract'
          ? 'running'
          : !brief
            ? 'todo'
            : has('draft')
              ? 'todo'
              : has('refined')
                ? 'active'
                : 'done',
    },
    {
      n: null,
      label: 'Questions',
      detail: unanswered ? `${unanswered} open` : null,
      state: unanswered ? 'blocked' : brief?.extraction ? 'done' : 'todo',
    },
    {
      n: 4,
      label: 'Matching',
      // An empty ranking is a finished stage, not a stalled one: the brief can still be
      // composed from the brand constants alone.
      detail: matches.length ? `${matches.length} references` : visual ? 'no references' : null,
      state:
        running === 'match'
          ? 'running'
          : matches.length || visual
            ? 'done'
            : has('ready')
              ? 'active'
              : 'todo',
    },
    {
      n: 5,
      label: 'Composition',
      state: composing
        ? 'running'
        : isFailed
          ? 'failed'
          : visual?.scene_image_asset_id
            ? 'done'
            : matches.length || visual
              ? 'active'
              : 'todo',
    },
    {
      n: 6,
      label: 'Packshot',
      state: isFailed
        ? 'failed'
        : visual?.final_image_asset_id
          ? 'done'
          : composing
            ? 'running'
            : 'todo',
    },
    {
      n: null,
      label: 'Export',
      state: visual?.status === 'composed' ? 'done' : 'todo',
    },
  ]
}

/**
 * `primaryReference` sentinel for "build from none of them".
 *
 * Distinct from null, which means the ranking's own choice — the top match. Choosing this
 * inherits nothing and attaches no reference image to the render, so the layout is built
 * from the brief and the Brand DNA alone.
 *
 * The same literal as `NO_PACKSHOT`, and a different field: this one goes to
 * `primary_reference_id`, that one to `product_id`. They are named separately because the
 * shared spelling is a coincidence — the product sentinel used to be typed out inline at every
 * use, next to this constant, which is one rename away from a bug nothing would catch.
 */
const NO_REFERENCE = '__none__'

/** Rebuild the ranked match list from a stored visual, so reopening a past brief doesn't
 * have to re-run the matching engine to redraw what it already decided. */
function matchesFromVisual(visual: GeneratedVisual, references: ReferenceAsset[]): Match[] {
  return visual.matched_reference_ids.flatMap((refId) => {
    const asset = references.find((r) => r.id === refId)
    if (!asset) return []
    const contributes = Object.entries(visual.match_provenance ?? {})
      .filter(([, provenance]) => provenance?.reference_id === refId)
      .map(([element]) => element)
    return [
      {
        reference_id: refId,
        score: visual.match_scores?.[refId] ?? 0,
        contributes,
        image_asset_id: asset.image_asset_id,
        layout_archetype: asset.layout_archetype,
      },
    ]
  })
}

/* --------------------------------------------------------- open questions */

/** The select's "none of these" row, kept out of the answer values themselves. */
const OWN_ANSWER = '__own__'

/**
 * One open question from the extraction.
 *
 * Most of these are answered with one of a handful of standard replies — the promotion is
 * 1+1, the audience is families, the channel is the in-store screen — and typing those out
 * is work the studio can save. So the usual answers are offered as a list where the topic
 * is recognised, with the marketer's own wording always one click away: the shortlist is a
 * shortcut, never the set of allowed answers. Questions too specific to shortlist stay
 * plain free text.
 */
function OpenQuestionField({
  question,
  value,
  onChange,
}: {
  question: string
  value: string
  onChange: (value: string) => void
}) {
  const suggestions = useMemo(() => answerSuggestions(question), [question])
  const [own, setOwn] = useState(false)
  const listed = suggestions.length > 0 && !own

  return (
    <div>
      <Label className="normal-case">{question}</Label>
      {listed ? (
        <Select
          value={suggestions.includes(value) ? value : ''}
          onChange={(e) => {
            if (e.target.value === OWN_ANSWER) {
              setOwn(true)
              onChange('')
            } else {
              onChange(e.target.value)
            }
          }}
        >
          <option value="">Pick an answer…</option>
          {suggestions.map((suggestion) => (
            <option key={suggestion} value={suggestion}>
              {suggestion}
            </option>
          ))}
          <option value={OWN_ANSWER}>Something else — write my own…</option>
        </Select>
      ) : (
        <>
          <Input
            value={value}
            autoFocus={own}
            placeholder="Your answer"
            onChange={(e) => onChange(e.target.value)}
          />
          {suggestions.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setOwn(false)
                onChange('')
              }}
              className="mt-1 text-[11px] font-semibold text-fg-subtle underline-offset-2 hover:text-primary hover:underline"
            >
              Back to the suggested answers
            </button>
          )}
        </>
      )}
    </div>
  )
}

/* -------------------------------------------------------- composing panel */

/* -------------------------------------------------------- composing panel */

function ComposingPanel({ progress }: { progress: ComposeProgress | null }) {
  const current = progress?.index ?? 1
  const rawLabel = progress?.label ?? 'Sourcing the packshot and developing the concept'
  const [label, detail] = rawLabel.split(' — ')

  // Only the steps this run has. A composition with no packshot to paste finishes at the
  // layout, so the last three never happen — shown regardless, the bar stopped at 3 of 6 and
  // three cards sat greyed out as "still to come" for a job that had already returned.
  const steps = useMemo(() => {
    const active = progress?.steps
    if (!active?.length) return COMPOSE_STEPS
    return COMPOSE_STEPS.filter((step) => active.includes(step.key))
  }, [progress?.steps])
  const total = steps.length

  return (
    <Card raised className="overflow-hidden border-primary/40 bg-surface shadow-raised animate-rise w-full my-4">
      <div className="p-5 sm:p-6 border-b border-line bg-surface-2/60 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="size-11 rounded-xl bg-primary-soft text-primary flex items-center justify-center shrink-0 shadow-sm">
            <Loader2 className="size-5 animate-spin" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <Badge tone="brand">Stage 5 — Visual Composition</Badge>
              <h3 className="font-display text-base sm:text-lg font-bold text-fg">
                {label || 'Sourcing the packshot and developing the concept'}
              </h3>
            </div>
            {detail && <p className="text-xs text-fg-muted mt-1 font-medium">{detail}</p>}
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs font-semibold text-fg-muted">
          <span className="px-3.5 py-1.5 rounded-full bg-primary-soft text-primary font-bold shadow-xs">
            Step {current} of {total}
          </span>
          <span className="hidden sm:inline text-fg-subtle">
            ~30-45s live model generation
          </span>
        </div>
      </div>

      <div className="p-5 sm:p-6 space-y-6">
        <ProgressBar
          value={progress ? (current - 0.5) / total : 1 / total}
          className="h-2.5 rounded-full"
        />

        <div
          className={cn(
            'grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3.5',
            // Six across only when there are six. Fixed at six, a three-step run laid its
            // cards across half the panel and left the other half blank.
            total > 3 ? 'xl:grid-cols-6' : 'xl:grid-cols-3'
          )}
        >
          {steps.map((step, index) => {
            const stepNum = index + 1
            const state = stepNum < current ? 'done' : stepNum === current ? 'running' : 'todo'
            return (
              <div
                key={step.key}
                className={cn(
                  'flex flex-col justify-between p-4 rounded-xl border transition-all duration-300 min-h-[135px]',
                  state === 'running'
                    ? 'border-primary/60 bg-primary-soft/40 shadow-sm ring-1 ring-primary/30'
                    : state === 'done'
                      ? 'border-ok-line/60 bg-ok-tint/30 text-fg-muted'
                      : 'border-line bg-surface-2/40 text-fg-subtle opacity-70'
                )}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2.5">
                    <span className="text-[11px] font-mono font-bold tracking-wider text-fg-muted">
                      0{stepNum}
                    </span>
                    {state === 'done' ? (
                      <div className="size-5 rounded-full bg-ok text-white flex items-center justify-center shadow-xs shrink-0">
                        <Check className="size-3 stroke-[3]" />
                      </div>
                    ) : state === 'running' ? (
                      <div className="size-5 rounded-full bg-primary text-white flex items-center justify-center shadow-xs shrink-0">
                        <Loader2 className="size-3 animate-spin stroke-[3]" />
                      </div>
                    ) : (
                      <div className="size-5 rounded-full border border-line-strong bg-surface flex items-center justify-center text-[10px] font-bold text-fg-subtle shrink-0">
                        {stepNum}
                      </div>
                    )}
                  </div>

                  <p className={cn(
                    'text-xs font-bold leading-snug',
                    state === 'running' ? 'text-primary' : state === 'done' ? 'text-fg' : 'text-fg-subtle'
                  )}>
                    {step.label}
                  </p>
                </div>

                {step.description && (
                  <p className="text-[11px] text-fg-muted mt-2.5 leading-relaxed">
                    {step.description}
                  </p>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </Card>
  )
}

/* ------------------------------------------------------------- workspace */

export function BriefWorkspace({
  brandId,
  briefId,
  products,
  references,
  onProductsChanged,
}: {
  brandId: string
  briefId?: string
  products: Product[]
  references: ReferenceAsset[]
  onProductsChanged: () => void
}) {
  const toast = useToast()

  const [rawText, setRawText] = useState('')
  const [brief, setBrief] = useState<Brief | null>(null)
  const [matches, setMatches] = useState<Match[]>([])
  const [visual, setVisual] = useState<GeneratedVisual | null>(null)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [productId, setProductId] = useState<string>('')
  // Formats to render *besides* the brief's own, which is always produced. Each one is a
  // separate 2K render, so nothing is ticked by default — the extra assets are a decision,
  // not a setting someone forgot to turn off.
  const [extraFormats, setExtraFormats] = useState<string[]>([])
  const [siblings, setSiblings] = useState<GeneratedVisual[]>([])
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [mode, setMode] = useState<'auto' | 'manual'>('auto')
  const [view, setView] = useState<'brief' | 'artwork'>('brief')
  const [loadingBrief, setLoadingBrief] = useState(false)
  const [enhancingDraft, setEnhancingDraft] = useState(false)

  const handleEnhanceDraft = async () => {
    if (!rawText.trim()) return
    setEnhancingDraft(true)
    try {
      const res = await api.enhanceDraft(rawText, undefined, brandId)
      setRawText(res.enhanced_text)
      toast('success', 'Gemini AI generated a professional retail campaign brief with full brand & date context!')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Brief enhancement failed'
      toast('danger', msg)
    } finally {
      setEnhancingDraft(false)
    }
  }

  // Interactive UI states
  const [lightbox, setLightbox] = useState<{ src: string; title?: string } | null>(null)
  const [editingBriefText, setEditingBriefText] = useState(false)
  const [editedRawText, setEditedRawText] = useState('')
  const [briefFormat, setBriefFormat] = useState<'preview' | 'source'>('preview')
  const [editorTab, setEditorTab] = useState<'write' | 'preview'>('write')

  /** Which reference this composition builds from, and what it takes from it.
   *
   * Nothing until the marketer picks one: inheriting a layout from past work is a decision
   * about what this campaign is allowed to look like, and it should be made on purpose
   * rather than fall out of a ranking nobody was asked to approve. Null means the ranking's
   * own choice — the top match — which is what a stored composition restores to. */
  const [primaryReference, setPrimaryReference] = useState<string | null>(NO_REFERENCE)
  const [elements, setElements] = useState<string[]>(DEFAULT_ELEMENTS)

  /** Nothing is taken from past work — either because the marketer said so, or because the
   * ranking came back empty and there is nothing to take. */
  const noReference = primaryReference === NO_REFERENCE || matches.length === 0

  /** Set between creating a brief and the URL catching up, so the route sync below doesn't
   * read the id-less hash as "the user asked for a new brief" and wipe what we just made. */
  const pendingId = useRef<string | null>(null)

  const composing = visual?.status === 'composing'
  const analysedReferences = references.filter((r) => r.analyzed).length

  const reset = useCallback(() => {
    setBrief(null)
    setMatches([])
    setVisual(null)
    setAnswers({})
    setRawText('')
    setError(null)
    setView('brief')
    setPrimaryReference(NO_REFERENCE)
    setElements(DEFAULT_ELEMENTS)
  }, [])

  // The URL owns which brief is open: the campaigns gallery links straight here, and a
  // reload has to land back on the same brief rather than an empty form.
  useEffect(() => {
    if (!briefId) {
      if (pendingId.current) return
      if (brief) reset()
      return
    }
    pendingId.current = null
    if (briefId === brief?.id) return

    // A different brief is being opened, so nothing from the last one may survive into it:
    // its ranking would leave the render controls claiming stage 6 had run for this brief,
    // and its answers are keyed by question text and would be re-submitted against
    // questions this brief never asked.
    setMatches([])
    setVisual(null)
    setAnswers({})
    setProductId('')
    setError(null)
    setLoadingBrief(true)
    void (async () => {
      try {
        const loaded = await api.getBrief(briefId)
        setBrief(loaded)
        const stored = await api.getVisual(briefId).catch(() => null)
        if (stored) {
          setVisual(stored)
          setMatches(matchesFromVisual(stored, references))
          setView(stored.scene_image_asset_id ? 'artwork' : 'brief')
          // Reopen on the settings this visual was actually composed with, so regenerating
          // repeats what is on screen rather than reverting to the defaults — including
          // when it inherited nothing, and when it took the ranking's own choice, which is
          // no longer where a fresh brief starts.
          const chosen = stored.quality_report?.technique
          if (chosen?.primary_reference_id) setPrimaryReference(chosen.primary_reference_id)
          else if (chosen?.elements?.length) setPrimaryReference(null)
          if (chosen?.elements?.length) setElements(chosen.elements)
        } else {
          // A brief that has not been composed starts where a new one does, rather than
          // inheriting whichever reference the last brief in this session was built from.
          setPrimaryReference(NO_REFERENCE)
          setElements(DEFAULT_ELEMENTS)
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
      } finally {
        setLoadingBrief(false)
      }
    })()
  }, [briefId, brief, references, reset])

  // The reference library is loaded by the shell, so on a deep link it can arrive after the
  // visual does — in which case the ranked list has to be rebuilt once it turns up, or the
  // rail would report a matching stage that plainly already ran.
  useEffect(() => {
    if (!visual || matches.length > 0 || references.length === 0) return
    if (visual.matched_reference_ids.length === 0) return
    setMatches(matchesFromVisual(visual, references))
  }, [visual, matches.length, references])

  // Stages 6a-9 run in the background.
  usePolling({
    active: composing,
    fetcher: () => api.getVisual(brief!.id),
    onData: (fresh) => {
      setVisual(fresh)
      if (fresh?.status === 'composed') {
        toast('success', 'Campaign visual ready')
        onProductsChanged() // composition may have sourced a packshot of its own
      }
    },
    done: (v) => Boolean(v && (v.status === 'composed' || v.status === 'failed')),
  })

  // Every format this brief has been rendered in. Keyed off the primary visual rather than
  // fetched at each call site, so opening a brief, composing, and every poll in between all
  // keep the strip below the artwork in step with one effect.
  //
  // The step is in the dependencies because the other formats render alongside this one and
  // finish on their own schedule. Without it the strip was fetched once when composing
  // started and not again until it ended, so a nine-format brief spent a minute showing the
  // last run's artwork under a caption saying it was rendering.
  useEffect(() => {
    if (!brief?.id) {
      setSiblings([])
      return
    }
    let cancelled = false
    void api
      .listVisuals(brief.id)
      .then((all) => !cancelled && setSiblings(all))
      .catch(() => !cancelled && setSiblings([]))
    return () => {
      cancelled = true
    }
  }, [brief?.id, visual?.id, visual?.status, visual?.progress?.step])

  /**
   * One action at a time, enforced here rather than on each button.
   *
   * `busy` disables the buttons, but it cannot stop a second ⌘↵ landing before React has
   * re-rendered them — and a second run is not merely wasted work: the two chains race over
   * the same brief, and stage 3 writes one row per brief, so whichever extraction commits
   * second fails on the unique key and the marketer is shown an error for a brief that
   * extracted perfectly well.
   */
  const busyRef = useRef(false)

  const run = async (label: string, action: () => Promise<void>) => {
    if (busyRef.current) return
    busyRef.current = true
    setBusy(label)
    setError(null)
    try {
      await action()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      busyRef.current = false
      setBusy(null)
    }
  }

  /** Stage 6 has run: take on its ranking, and the visual row it wrote it into.
   *
   * That row is what the render controls compose into, so it has to be picked up even when
   * the ranking came back empty — otherwise a brand with no analysed references is left
   * looking at a "find matching references" button that has already been pressed. */
  const applyMatch = async (id: string, found: Match[]) => {
    setMatches(found)
    setBrief(await api.getBrief(id))
    setVisual(await api.getVisual(id).catch(() => null))
    if (found.length === 0) {
      toast(
        'info',
        'No analysed references for this brand — the visual will be built from the Brand ' +
          'DNA alone. Upload some in the brand studio to build from past work instead.',
      )
    }
  }

  /** Submit, refine, extract and match in one action, stopping only where the marketer is
   * genuinely needed: open questions raised by the extraction.
   *
   * Takes its starting brief as an argument rather than reading state, so a caller that has
   * just created one can chain straight on from it instead of waiting a render for `brief`
   * to catch up — which is what left a re-submitted brief sitting in `draft` with nothing
   * on screen to advance it. */
  const pipelineFrom = async (start: Brief | null) => {
    let current = start
    if (!current) {
      current = await api.createBrief(brandId, rawText.trim())
      pendingId.current = current.id
      setBrief(current)
      navigate({ name: 'brief', briefId: current.id })
    }

    if (current.status === 'draft') {
      setBusy('refine')
      current = await api.refineBrief(current.id)
      setBrief(current)
    }
    if (current.status === 'refined') {
      setBusy('extract')
      current = await api.extractBrief(current.id)
      setBrief(current)
    }
    if (current.status === 'needs_input') {
      toast('info', 'The brief left some things undetermined — answer them below.')
      return
    }

    setBusy('match')
    await applyMatch(current.id, await api.matchBrief(current.id))
  }

  const runPipeline = (start: Brief | null = brief) =>
    run('pipeline', () => pipelineFrom(start))

  /** "No reference" is sent as an explicitly empty selection: nothing inherited, and so
   * nothing attached — which is what the backend reads it as. */
  const technique = () =>
    noReference
      ? { primaryReferenceId: null, elements: [] }
      : { primaryReferenceId: primaryReference, elements }

  const compose = () =>
    run('compose', async () => {
      setVisual(await api.composeBrief(brief!.id, productId || undefined, technique(), extraFormats))
      setView('artwork')
    })

  const extraction = brief?.extraction
  const openQuestions = extraction?.open_questions ?? []
  const chosenProduct = products.find((p) => p.id === productId)
  const stages = stagesFor(brief, matches, visual, busy)
  const canRunFromScratch = rawText.trim().length > 0
  /** Submitted, but the pipeline hasn't taken it past refinement yet. */
  const unstarted = brief?.status === 'draft' || brief?.status === 'refined'
  const sameAsStandard =
    elements.length === DEFAULT_ELEMENTS.length &&
    DEFAULT_ELEMENTS.every((key) => elements.includes(key))
  /** Stage 6 has run once there is a visual to compose into — an empty ranking is a result,
   * not a failure, so a brand with no analysed references still gets its render controls. */
  const readyToRender = matches.length > 0 || Boolean(visual)

  /* ------------------------------------------------------- phase: compose */

  if (!brief && !loadingBrief) {
    return (
      // The composer sizes to its content: a brief is a few lines, and a viewport-tall input
      // box promises an essay nobody is going to write.
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div className="flex animate-rise flex-col">
          <Card raised>
            <CardHeader className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Badge tone="brand">Stage 1</Badge>
                  Describe the campaign
                </CardTitle>
                <CardDescription>
                  Write it however you'd write it to a colleague. Clean-up is the next stage's job.
                </CardDescription>
              </div>
              <SegmentedControl
                size="sm"
                value={mode}
                onChange={setMode}
                options={[
                  { value: 'auto', label: 'Auto', title: 'Refine, extract and match in one run' },
                  { value: 'manual', label: 'Step by step', title: 'Run each pipeline stage yourself' },
                ]}
              />
            </CardHeader>

            <CardContent className="flex flex-col gap-4">
              <Textarea
                rows={5}
                value={rawText}
                autoFocus
                placeholder={
                  'e.g. Coacăze roșii, caserolă 125 g, −44% cu Act For Good, 22–28 iulie 2026. ' +
                  'Post social 1:1 pentru familii…'
                }
                aria-label="Marketing brief"
                className="min-h-28 resize-y text-[15px] leading-relaxed"
                onChange={(e) => setRawText(e.target.value)}
                onKeyDown={(e) => {
                  if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && canRunFromScratch) {
                    void runPipeline()
                  }
                }}
              />

              <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                <button
                  type="button"
                  onClick={() => setProductId(productId === NO_PACKSHOT ? '' : NO_PACKSHOT)}
                  className={cn(
                    "inline-flex items-center gap-2.5 px-3 py-1.5 rounded-full border text-xs font-medium transition-all cursor-pointer",
                    productId === NO_PACKSHOT
                      ? "border-primary-ring bg-primary-soft text-primary shadow-xs"
                      : "border-line bg-surface hover:border-fg-subtle text-fg-muted hover:text-fg"
                  )}
                >
                  <div className={cn(
                    "size-4 rounded-full border flex items-center justify-center transition-all shrink-0",
                    productId === NO_PACKSHOT ? "border-primary bg-primary text-white" : "border-line bg-surface-2"
                  )}>
                    {productId === NO_PACKSHOT && <Check className="size-2.5 text-white" strokeWidth={3} />}
                  </div>
                  <span className="font-semibold">Pure AI Hero Visual Staging</span>
                  <span className="text-fg-subtle font-normal hidden sm:inline">• No packshot file required</span>
                  <Sparkles className="size-3.5 text-primary shrink-0 opacity-80 ml-0.5" />
                </button>

                <Button
                  size="xs"
                  variant="ghost"
                  loading={enhancingDraft}
                  disabled={!rawText.trim()}
                  onClick={handleEnhanceDraft}
                  className="text-primary hover:bg-primary-soft font-semibold text-xs border border-primary-ring/40 rounded-full px-3 py-1"
                  title="Structure and enrich brief with Gemini 3.6 Flash"
                >
                  <Sparkles className="size-3 text-primary" />
                  <span>Enrich Brief with Gemini</span>
                </Button>
              </div>

              <PromotionsCatalog rawText={rawText} onUpdateRawText={setRawText} brandId={brandId} />

              <div className="shrink-0">
                <SectionLabel className="mb-2">Start from a brief we ship</SectionLabel>
                <div className="flex flex-wrap gap-2">
                  {PRESETS.map((preset) => (
                    <button
                      key={preset.id}
                      type="button"
                      onClick={() => setRawText(preset.text)}
                      className="group inline-flex items-center gap-2 rounded-lg border border-line bg-surface-2 px-3 py-1.5 text-left transition-colors hover:border-primary-ring hover:bg-primary-soft"
                    >
                      <span className="text-[13px] font-bold text-fg group-hover:text-primary-soft-fg">
                        {preset.label}
                      </span>
                      <span className="font-mono text-[10px] text-fg-subtle">{preset.hint}</span>
                    </button>
                  ))}
                </div>
              </div>
            </CardContent>

            <CardFooter className="justify-between">
              <div className="flex items-center gap-3">
                <Button
                  size="lg"
                  loading={busy !== null}
                  disabled={!canRunFromScratch}
                  onClick={() => void runPipeline()}
                >
                  {mode === 'auto' ? (
                    <>
                      <Play className="size-4" aria-hidden />
                      Run the pipeline
                    </>
                  ) : (
                    <>
                      Submit brief
                      <ArrowRight className="size-4" aria-hidden />
                    </>
                  )}
                </Button>
                <span className="hidden items-center gap-1.5 text-[11px] text-fg-subtle sm:inline-flex">
                  <Kbd>⌘</Kbd>
                  <Kbd>↵</Kbd>
                </span>
              </div>
              {rawText.trim().length > 0 && (
                <span className="text-[11px] text-fg-subtle tabular-nums">
                  {rawText.trim().split(/\s+/).length} words
                </span>
              )}
            </CardFooter>
          </Card>

          {error && (
            <Alert tone="danger" title="Something went wrong" className="mt-4">
              {error}
            </Alert>
          )}
        </div>

        {/* ------------------------------------------------- what happens next */}
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">What happens to it</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3.5">
              {[
                ['Refined & structured', 'Clarity only — scope and direction are never changed.'],
                ['Matched to your own work', 'Past visuals are ranked for you — pick one to build from, or none.'],
                ['Written, then rendered', 'The copy deck is decided before a pixel is drawn.'],
                ['Real packshot composited', 'The product is your photograph, not a generated guess.'],
              ].map(([title, body], index) => (
                <div key={title} className="flex gap-3">
                  <span className="grid size-6 shrink-0 place-items-center rounded-lg bg-primary-soft text-[11px] font-bold text-primary-soft-fg">
                    {index + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="text-[13px] font-bold text-fg">{title}</p>
                    <p className="mt-0.5 text-xs leading-relaxed text-fg-muted">{body}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Studio readiness</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {[
                {
                  icon: Layers,
                  label: 'Analysed references',
                  value: analysedReferences,
                  ok: analysedReferences > 0,
                  need: 'Matching has nothing to work from',
                },
                {
                  icon: Package,
                  label: 'Product packshots',
                  value: products.length,
                  ok: products.length > 0,
                  need: 'The product area will be left empty',
                },
              ].map(({ icon: Icon, label, value, ok, need }) => (
                <div
                  key={label}
                  className="flex items-center gap-3 rounded-xl border border-line bg-surface-2 px-3 py-2.5"
                >
                  <Icon className={cn('size-4 shrink-0', ok ? 'text-ok' : 'text-warn')} aria-hidden />
                  <div className="min-w-0 flex-1">
                    <p className="text-[13px] font-bold text-fg">
                      {value} <span className="font-medium text-fg-muted">{label.toLowerCase()}</span>
                    </p>
                    {!ok && <p className="text-[11px] text-warn">{need}</p>}
                  </div>
                </div>
              ))}
              <Button
                variant="secondary"
                size="sm"
                className="w-full"
                onClick={() => navigate({ name: 'brand' })}
              >
                Open brand studio
                <ArrowRight className="size-3.5" aria-hidden />
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  /* ------------------------------------------- phases: review and artwork */

  const briefPanel = (
    <div className="space-y-5">
      {/* ------------------------------------------------ Stage 1/2: the brief */}
      <Card>
        <CardHeader className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Badge tone="brand">Stages 1–2</Badge>
              The brief
            </CardTitle>
            <CardDescription>
              As submitted, and as refined — clarity only, scope and direction unchanged.
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            {/* Stage 2 formats with headings and bullets, so the refined brief is markdown —
                readable rendered, checkable as source. */}
            <SegmentedControl
              size="sm"
              value={briefFormat}
              onChange={setBriefFormat}
              options={[
                { value: 'preview', label: 'Preview', title: 'Render the brief as markdown' },
                { value: 'source', label: 'Source', title: 'Show the text exactly as stored' },
              ]}
            />
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                setEditedRawText(brief?.raw_text ?? '')
                setEditorTab('write')
                setEditingBriefText(true)
              }}
            >
              <SquarePen className="size-3.5" aria-hidden />
              Tweak
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label>As submitted</Label>
            <div className="rounded-xl border border-line bg-surface-2 p-3 text-fg-muted">
              {briefFormat === 'preview' ? (
                <Markdown source={brief?.raw_text ?? ''} />
              ) : (
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{brief?.raw_text}</p>
              )}
            </div>
          </div>
          {brief?.refined_text && (
            <div className="animate-rise">
              <Label className="text-primary-soft-fg">Refined</Label>
              <div className="rounded-xl border border-primary-ring/50 bg-primary-soft p-3 text-fg">
                {briefFormat === 'preview' ? (
                  <Markdown source={brief.refined_text} />
                ) : (
                  <p className="text-sm leading-relaxed whitespace-pre-wrap">{brief.refined_text}</p>
                )}
              </div>
            </div>
          )}
        </CardContent>
        {brief && brief.status !== 'composed' && (mode === 'manual' || unstarted) && (
          <CardFooter className="gap-2">
            {/* Auto mode chains the stages, so it needs only one button — but it does need
                that button, or a brief that lands here unrefined (re-submitted from Tweak, or
                opened from the gallery as a draft) has nothing on screen to advance it. */}
            {mode === 'auto' ? (
              <Button loading={busy !== null} onClick={() => void runPipeline()}>
                <Play className="size-4" aria-hidden />
                Run the pipeline
              </Button>
            ) : brief.status === 'draft' ? (
              <Button
                loading={busy === 'refine'}
                onClick={() =>
                  run('refine', async () => setBrief(await api.refineBrief(brief.id)))
                }
              >
                <Wand2 className="size-4" aria-hidden />
                Refine for clarity
              </Button>
            ) : brief.status === 'refined' ? (
              <Button
                loading={busy === 'extract'}
                onClick={() =>
                  run('extract', async () => setBrief(await api.extractBrief(brief.id)))
                }
              >
                Extract structured brief
                <ArrowRight className="size-4" aria-hidden />
              </Button>
            ) : (
              <span className="text-sm font-medium text-fg-subtle">Refined and extracted.</span>
            )}
          </CardFooter>
        )}
      </Card>

      {/* ------------------------------------ Stage 3: the structured brief */}
      {extraction && (
        <Card className="animate-rise">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Badge tone="brand">Stage 3</Badge>
              Structured brief
            </CardTitle>
            <CardDescription>
              Anything the brief didn't determine is left blank and raised as a question — never
              guessed.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
            <Field label="Objective" value={extraction.objective} className="sm:col-span-2" />
            <Field label="Offer mechanic" value={extraction.offer_mechanic} />
            <Field label="Audience" value={extraction.audience} />
            <Field label="Tone" value={extraction.tone} />
            <Field label="Call to action" value={extraction.cta} />
            {/* The format is never left undetermined — an unstated one settles on the house
                standard — so it is stated here with the size it will actually export at. */}
            <Field
              label="Format"
              value={
                extraction.format
                  ? `${extraction.format} · ${formatSpec(extraction.format).size} px`
                  : null
              }
            />
            <Field label="Channel" value={extraction.channel} />
            <Field label="Language" value={extraction.language} />
            <Field label="Products" value={extraction.products.join(', ') || null} />
            <Field
              label="Mandatory elements"
              value={extraction.mandatory_elements.join('; ') || null}
              className="sm:col-span-2"
            />
          </CardContent>

          {openQuestions.length > 0 && (
            <>
              <CardContent className="border-t border-line bg-warn-tint/40">
                <Alert
                  tone="warning"
                  icon={<AlertTriangle className="size-4" aria-hidden />}
                  title={`${openQuestions.length} open question${openQuestions.length === 1 ? '' : 's'} — the pipeline is waiting on you`}
                >
                  These fields couldn't be determined from the brief. Answer what you can — the
                  brief is re-extracted with your answers folded in.
                </Alert>
                <div className="mt-4 space-y-3">
                  {openQuestions.map((question) => (
                    <OpenQuestionField
                      key={question}
                      question={question}
                      value={answers[question] ?? ''}
                      onChange={(value) => setAnswers({ ...answers, [question]: value })}
                    />
                  ))}
                </div>
              </CardContent>
              <CardFooter>
                <Button
                  loading={busy === 'answers'}
                  disabled={!Object.values(answers).some((v) => v.trim())}
                  onClick={() =>
                    run('answers', async () => {
                      const filled = Object.fromEntries(
                        Object.entries(answers).filter(([, v]) => v.trim()),
                      )
                      const updated = await api.answerQuestions(brief!.id, filled)
                      setBrief(updated)
                      setAnswers({})
                      if (updated.status === 'ready' && mode === 'auto') {
                        setBusy('match')
                        await applyMatch(updated.id, await api.matchBrief(updated.id))
                      }
                    })
                  }
                >
                  Submit answers and re-extract
                  <ArrowRight className="size-4" aria-hidden />
                </Button>
              </CardFooter>
            </>
          )}

          {openQuestions.length === 0 && !readyToRender && (
            <CardFooter>
              <Button
                loading={busy === 'match' || busy === 'pipeline'}
                onClick={() =>
                  run('match', async () => {
                    await applyMatch(brief!.id, await api.matchBrief(brief!.id))
                  })
                }
              >
                <Sparkles className="size-4" aria-hidden />
                Find matching references
              </Button>
            </CardFooter>
          )}
        </Card>
      )}
    </div>
  )

  const renderPanel = (
    <div className="space-y-5">
      {/* --------------------------------- Stage 4: matched references */}
      {readyToRender && (
        <Card className="animate-rise">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Badge tone="brand">Stage 4</Badge>
              Matched references
            </CardTitle>
            <CardDescription>
              Ranked by fit, and none of them in use until you pick one. The chips show which
              structural decision each reference would contribute.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2.5">
              {matches.map((match, index) => {
                const chosen = noReference
                  ? false
                  : primaryReference
                    ? match.reference_id === primaryReference
                    : index === 0
                return (
                <li
                  key={match.reference_id}
                  className={cn(
                    'flex gap-3 rounded-xl border p-2.5 transition-colors',
                    chosen
                      ? 'border-primary-ring bg-primary-soft'
                      : 'border-line bg-surface-2/60 hover:border-line-strong',
                  )}
                >
                  <button
                    type="button"
                    onClick={() =>
                      setLightbox({
                        src: assetUrl(match.image_asset_id),
                        title: match.layout_archetype ?? 'Matched reference',
                      })
                    }
                    className="group relative h-20 w-24 shrink-0 overflow-hidden rounded-lg bg-studio ring-1 ring-line"
                    title="View full resolution"
                  >
                    <AssetImage
                      src={assetUrl(match.image_asset_id)}
                      alt=""
                      label="missing"
                      className="size-full object-contain p-0.5 transition-transform group-hover:scale-105"
                    />
                    <span className="absolute inset-0 grid place-items-center bg-studio/50 text-white opacity-0 transition-opacity group-hover:opacity-100">
                      <ZoomIn className="size-4" aria-hidden />
                    </span>
                  </button>
                  <div className="min-w-0 flex-1">
                    {/* This row lives in a 24rem column beside a 6rem thumbnail, so it wraps
                        rather than pushing the selection control out through the card edge. */}
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                      <Badge tone={index === 0 ? 'brand' : 'neutral'}>#{index + 1}</Badge>
                      <ScoreBar score={match.score} className="shrink-0" />
                      {chosen ? (
                        <Badge tone="success">
                          <Check className="size-3" strokeWidth={3} aria-hidden />
                          in use
                        </Badge>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setPrimaryReference(match.reference_id)}
                          className="rounded-md text-[11px] font-semibold text-fg-subtle underline-offset-2 hover:text-primary hover:underline"
                        >
                          use this
                        </button>
                      )}
                    </div>
                    <p className="mt-1.5 truncate text-[13px] font-bold text-fg">
                      {match.layout_archetype ?? 'Standard layout'}
                    </p>
                    {match.contributes.length > 0 ? (
                      // The top match often supplies every element, and a dozen chips buries
                      // the rest of the panel — the tail is available on hover. Green only
                      // where the reference is actually in use: on an unpicked row these are
                      // what it would supply if you picked it, and colouring that like a
                      // decision is how the ranking ends up looking like it applied itself.
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {match.contributes.slice(0, 4).map((element) => (
                          <Badge
                            key={element}
                            tone={chosen ? 'success' : 'outline'}
                            className="max-w-full"
                          >
                            <span className="truncate">{elementLabel(element)}</span>
                          </Badge>
                        ))}
                        {match.contributes.length > 4 && (
                          <Badge
                            tone="outline"
                            title={match.contributes.slice(4).map(elementLabel).join(', ')}
                          >
                            +{match.contributes.length - 4} more
                          </Badge>
                        )}
                      </div>
                    ) : (
                      <p className="mt-1.5 text-[11px] text-fg-subtle">
                        {chosen
                          ? 'nothing of its own to add'
                          : 'covered by a higher-ranked match — pick it to build from it anyway'}
                      </p>
                    )}
                  </div>
                </li>
                )
              })}

              {/* Declining the whole ranking. The matching engine's answer is a suggestion,
                  and a campaign that should not look like anything this brand has run
                  before has to be able to say so — nothing is inherited and no reference
                  image is attached, so the layout is built from the brief and the Brand DNA
                  alone. */}
              <li
                className={cn(
                  'flex gap-3 rounded-xl border p-2.5 transition-colors',
                  noReference
                    ? 'border-primary-ring bg-primary-soft'
                    : 'border-dashed border-line bg-surface-2/60 hover:border-line-strong',
                )}
              >
                <span
                  className={cn(
                    'grid h-20 w-24 shrink-0 place-items-center rounded-lg border border-dashed',
                    noReference ? 'border-primary-ring text-primary' : 'border-line text-fg-subtle',
                  )}
                  aria-hidden
                >
                  <Ban className="size-5" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <Badge tone="neutral">none</Badge>
                    {noReference ? (
                      <Badge tone="success">
                        <Check className="size-3" strokeWidth={3} aria-hidden />
                        in use
                      </Badge>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setPrimaryReference(NO_REFERENCE)}
                        className="rounded-md text-[11px] font-semibold text-fg-subtle underline-offset-2 hover:text-primary hover:underline"
                      >
                        use none
                      </button>
                    )}
                  </div>
                  <p className="mt-1.5 text-[13px] font-bold text-fg">
                    No reference {matches.length > 0 && <span className="font-medium text-fg-subtle">— the default</span>}
                  </p>
                  <p className="mt-1 text-[11px] leading-relaxed text-fg-muted">
                    {matches.length === 0
                      ? 'Nothing matched — the layout is built from the brief and the Brand DNA alone.'
                      : 'Take nothing from past work: no reference is attached, and the whole layout is composed for this campaign.'}
                  </p>
                </div>
              </li>
            </ul>

            {/* What the composition inherits. Everything left off here is not described to
                the image model at all, so it has to invent it for this campaign — which is
                the point: the brand's furniture is reproduced, the creative work is not. */}
            <div className="mt-4 rounded-xl border border-line bg-surface-2/60 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <SectionLabel className="mb-0">What to take from it</SectionLabel>
                <button
                  type="button"
                  onClick={() => setElements(DEFAULT_ELEMENTS)}
                  disabled={sameAsStandard || noReference}
                  className="text-[11px] font-semibold text-fg-subtle underline-offset-2 hover:text-primary hover:underline disabled:pointer-events-none disabled:opacity-40"
                >
                  Reset to standard
                </button>
              </div>
              <p className="mt-1 text-[11px] leading-relaxed text-fg-muted">
                {noReference
                  ? matches.length === 0
                    ? 'There is nothing to inherit — every element is built fresh for this campaign.'
                    : 'No reference is in use, so every element is built fresh. Pick a reference above to inherit any of these.'
                  : 'Anything left off is built fresh for this campaign instead of copied.'}
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {TECHNIQUE_ELEMENTS.map((element) => {
                  // With no reference in use nothing is inherited, so the chips show as off
                  // rather than describing a selection the render would not act on.
                  const on = !noReference && elements.includes(element.key)
                  return (
                    <button
                      key={element.key}
                      type="button"
                      aria-pressed={on}
                      disabled={noReference}
                      title={element.hint}
                      onClick={() =>
                        setElements(
                          on
                            ? elements.filter((key) => key !== element.key)
                            : [...elements, element.key],
                        )
                      }
                      className={cn(
                        'inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[12px] font-semibold transition-colors disabled:pointer-events-none disabled:opacity-40',
                        on
                          ? 'border-primary-ring bg-primary-soft text-primary-soft-fg'
                          : 'border-line bg-surface text-fg-subtle hover:border-line-strong hover:text-fg-muted',
                      )}
                    >
                      {on ? (
                        <Check className="size-3" strokeWidth={3} aria-hidden />
                      ) : (
                        <Plus className="size-3" aria-hidden />
                      )}
                      {element.label}
                    </button>
                  )
                })}
              </div>
            </div>
            {/* ------------------------------------------------ output formats */}
            <div className="mt-5 border-t border-line pt-4">
              <SectionLabel>Also render for</SectionLabel>
              <p className="mt-1 mb-2.5 text-xs text-fg-muted">
                The brief asks for{' '}
                <span className="font-semibold text-fg">
                  {extraction?.format ?? DEFAULT_FORMAT}
                </span>
                , which is always produced. Tick any other placement you need — each one is
                laid out for its own frame rather than cropped from the square, so a story
                keeps its headline.
              </p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(FORMAT_SPECS)
                  .filter(([ratio]) => ratio !== (extraction?.format ?? DEFAULT_FORMAT))
                  .map(([ratio, spec]) => {
                    const on = extraFormats.includes(ratio)
                    return (
                      <button
                        key={ratio}
                        type="button"
                        title={`${spec.label} — ${spec.size}`}
                        aria-pressed={on}
                        onClick={() =>
                          setExtraFormats((current) =>
                            on ? current.filter((r) => r !== ratio) : [...current, ratio],
                          )
                        }
                        className={cn(
                          'inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold ring-1 transition-colors',
                          on
                            ? 'bg-primary text-white ring-primary'
                            : 'bg-surface text-fg-muted ring-line hover:bg-surface-2 hover:text-fg',
                        )}
                      >
                        {on ? (
                          <Check className="size-3" strokeWidth={3} aria-hidden />
                        ) : (
                          <Plus className="size-3" aria-hidden />
                        )}
                        {ratio}
                        <span className="font-mono opacity-60">{spec.size}</span>
                      </button>
                    )
                  })}
              </div>
              {extraFormats.length > 0 && (
                <p className="mt-2 text-[11px] text-fg-subtle">
                  {extraFormats.length + 1} assets — each is a separate render, so this takes
                  roughly as long as the slowest of them.
                </p>
              )}
            </div>
          </CardContent>
          <CardFooter className="flex-wrap items-end gap-4">
            <div className="min-w-[200px] flex-1 space-y-3">
              <Label>Packshot attachment options</Label>

              {/* Thick selection button for submitting without attaching a packshot image */}
              <button
                type="button"
                onClick={() => setProductId(productId === NO_PACKSHOT ? '' : NO_PACKSHOT)}
                className={cn(
                  'w-full flex items-center justify-between rounded-xl border-2 p-3 text-left transition-all shadow-sm',
                  productId === NO_PACKSHOT
                    ? 'border-primary bg-primary-soft text-primary-soft-fg ring-2 ring-primary/20'
                    : 'border-line bg-surface-2/60 hover:border-line-strong text-fg-muted hover:text-fg',
                )}
              >
                <div className="flex items-center gap-3">
                  <span
                    className={cn(
                      'grid size-5 shrink-0 place-items-center rounded-full border-2 transition-colors',
                      productId === NO_PACKSHOT
                        ? 'border-primary bg-primary text-white'
                        : 'border-line-strong bg-transparent',
                    )}
                  >
                    {productId === NO_PACKSHOT && <Check className="size-3" strokeWidth={3} />}
                  </span>
                  <div>
                    <p className="text-[13px] font-bold text-fg">
                      Submit your campaign brief without attaching a product packshot image file
                    </p>
                    <p className="text-[11px] font-normal text-fg-muted">
                      Renders the complete visual with hero food staging and typeset offer block without pasting an external product cutout.
                    </p>
                  </div>
                </div>
                {productId === NO_PACKSHOT && <Badge tone="brand">Selected</Badge>}
              </button>

              {productId !== NO_PACKSHOT && (
                <div className="space-y-1.5 animate-rise">
                  <Label htmlFor="packshot-select" className="text-xs text-fg-muted">
                    Or select an attached product packshot
                  </Label>
                  <Select
                    id="packshot-select"
                    value={productId}
                    onChange={(e) => setProductId(e.target.value)}
                  >
                    <option value="">Match automatically from the brief</option>
                    {products.map((product) => (
                      <option key={product.id} value={product.id}>
                        {product.name}
                        {product.packshot_is_photograph === false ? ' — GENERATED' : ''}
                        {product.packshot_is_photograph !== false && product.packshot_note ? ' ⚠' : ''}
                      </option>
                    ))}
                  </Select>
                  {chosenProduct && <PackshotProvenance product={chosenProduct} />}
                </div>
              )}
            </div>
            <Button
              size="lg"
              loading={busy === 'compose' || composing}
              onClick={() => void compose()}
            >
              <Sparkles className="size-4" aria-hidden />
              {visual?.final_image_asset_id ? 'Generate again' : 'Generate visual'}
            </Button>
          </CardFooter>
        </Card>
      )}
    </div>
  )

  const artworkPanel = visual && (
    <div className="space-y-5">
      {visual.status === 'failed' ? (
        <Alert tone="danger" title="Composition failed" icon={<AlertTriangle className="size-4" />}>
          {visual.error ?? 'Unknown error during visual composition'}
        </Alert>
      ) : (
        <>
          {visual.error && (
            <Alert tone="warning" title="Flagged before you sign this off" icon={<AlertTriangle className="size-4" />}>
              {visual.error}
            </Alert>
          )}

          <CampaignCanvas
            finalSrc={visual.final_image_asset_id ? assetUrl(visual.final_image_asset_id) : null}
            sceneSrc={visual.scene_image_asset_id ? assetUrl(visual.scene_image_asset_id) : null}
            ratio={extraction?.format}
            anchor={visual.product_anchor_bbox}
            downloadName={`carrefour-${visual.brief_id.slice(0, 8)}.png`}
            onZoom={(src, title) => setLightbox({ src, title })}
          />

          {/* The other formats this campaign was rendered in. Each is its own layout, not a
              crop of the one above, so they are worth looking at rather than assuming. */}
          {siblings.length > 1 && (
            <div>
              <SectionLabel className="mb-2">
                All {siblings.length} formats from this brief
              </SectionLabel>
              <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-4">
                {siblings.map((other) => {
                  // A format still rendering shows that it is, even when it has artwork on
                  // its row. That artwork is the previous run's, and a regenerate that left
                  // it on screen read as a format that had already finished — so the strip
                  // said "done" for a frame nobody had rendered yet.
                  const stale = other.status === 'composing'
                  const asset = other.final_image_asset_id ?? other.scene_image_asset_id
                  const src = !stale && asset ? assetUrl(asset) : null
                  const ratio = other.format ?? DEFAULT_FORMAT
                  const spec = formatSpec(ratio)
                  return (
                    <div key={other.id} className="space-y-1.5">
                      <button
                        type="button"
                        disabled={!src}
                        title={`${spec.label} — ${spec.size}`}
                        onClick={() =>
                          src && setLightbox({ src, title: `${ratio} · ${spec.size}` })
                        }
                        className="studio-mount block w-full rounded-xl p-2 transition-shadow enabled:hover:shadow-raised disabled:cursor-default"
                      >
                        <AspectBox ratio={ratio} className="rounded-md">
                          {src ? (
                            <AssetImage
                              src={src}
                              alt={`${ratio} version`}
                              className="absolute inset-0 size-full object-contain"
                            />
                          ) : (
                            <div className="absolute inset-0 grid place-content-center text-[11px] font-semibold text-studio-fg-muted">
                              {other.status === 'failed' ? 'failed' : 'rendering…'}
                            </div>
                          )}
                        </AspectBox>
                      </button>
                      <div className="flex items-center justify-between gap-1 px-0.5">
                        <span className="text-xs font-bold text-fg">{ratio}</span>
                        <span className="font-mono text-[10px] text-fg-subtle">{spec.size}</span>
                      </div>
                      {other.error && (
                        <p className="line-clamp-2 text-[10px] text-warn" title={other.error}>
                          {other.error}
                        </p>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              loading={busy === 'recompose'}
              onClick={() =>
                run('recompose', async () => {
                  setVisual(
                    await api.composeBrief(
                      brief!.id,
                      productId || undefined,
                      technique(),
                      extraFormats,
                    ),
                  )
                })
              }
            >
              <RefreshCw className="size-4" aria-hidden />
              Regenerate
            </Button>
            <Button variant="ghost" onClick={() => setView('brief')}>
              <FileText className="size-4" aria-hidden />
              Back to the brief
            </Button>
          </div>
        </>
      )}
    </div>
  )

  const auditPanel = visual && !composing && (
    <div className="space-y-3">
      {visual.concept && (
        <Disclosure title="Concept — what this visual is about" defaultOpen>
          <p className="font-display text-[15px] leading-snug font-bold text-fg">
            {visual.concept.hook}
          </p>
          <DefinitionList
            className="mt-3"
            rows={(
              [
                ['Occasion', visual.concept.occasion],
                ['Shopper insight', visual.concept.insight],
                ['Headline must assert', visual.concept.headline_direction],
                ['Staging', visual.concept.art_direction],
                ['Rejected as generic', visual.concept.avoid],
              ] as [string, string][]
            ).filter(([, value]) => value)}
          />
          <p className="mt-3 text-xs leading-relaxed text-fg-subtle">
            Decided before the copy was written, so a weak idea can be rejected here rather than
            argued about once it is set in type.
          </p>
        </Disclosure>
      )}

      {visual.copy_deck && (
        <Disclosure title="Copy deck — every word on the visual" defaultOpen>
          <DefinitionList rows={copyDeckRows(visual.copy_deck)} />
          <p className="mt-3 text-xs leading-relaxed text-fg-subtle">
            Written from the brief before the artwork was rendered, so prices, dates and the
            price-history disclosure can be checked against the brief rather than read back off the
            image.
          </p>
        </Disclosure>
      )}

      {visual.quality_report?.technique?.elements && (
        <Disclosure title="Taken from the references">
          <div className="flex flex-wrap gap-1.5">
            {TECHNIQUE_ELEMENTS.map((element) => {
              const taken = visual.quality_report?.technique?.elements?.includes(element.key)
              return (
                <Badge key={element.key} tone={taken ? 'success' : 'outline'} title={element.hint}>
                  {elementLabel(element.key)}
                </Badge>
              )
            })}
          </div>
          <p className="mt-3 text-xs leading-relaxed text-fg-subtle">
            {visual.quality_report.technique.elements.length === 0
              ? 'Nothing was taken from past work: no reference was described to the image ' +
                'model or attached to the render, so this layout was composed from the brief ' +
                'and the Brand DNA alone.'
              : "The highlighted elements were described to the image model from this brand's " +
                'past visuals. The rest were left out, so the layout had to compose them for ' +
                'this campaign rather than reproduce them.'}
          </p>
        </Disclosure>
      )}

      {visual.quality_report && (
        <Disclosure
          title="Pre-flight checks"
          meta={
            visual.quality_report.composite && (
              <Badge tone={visual.quality_report.composite.passed ? 'success' : 'warning'}>
                {visual.quality_report.composite.score}/10
              </Badge>
            )
          }
        >
          <ul className="space-y-2 text-xs">
            {visual.quality_report.scene_attempts?.map((attempt) => (
              <li key={attempt.attempt} className="rounded-lg border border-line bg-surface-2 p-2.5">
                <span className="font-bold text-fg">Layout render {attempt.attempt}</span>
                <span className="text-fg-muted">
                  {' — '}
                  {attempt.passed ? 'passed' : 'sent back'}
                  {attempt.score != null && ` (${attempt.score}/10)`}
                </span>
                {attempt.issues?.length ? (
                  <ul className="mt-1 list-disc pl-4 text-fg-muted">
                    {attempt.issues.map((issue) => (
                      <li key={issue}>{issue}</li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
            {visual.quality_report.composite && (
              <li className="rounded-lg border border-line bg-surface-2 p-3 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-fg">Finished Composite Quality</span>
                  <Badge tone={visual.quality_report.composite.passed ? 'success' : 'warning'}>
                    {visual.quality_report.composite.passed ? 'Passed' : 'Flagged'} ({visual.quality_report.composite.score}/10)
                  </Badge>
                </div>
                
                <div className="pt-2 border-t border-line/60">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-fg-muted block mb-1.5">
                    Technical Consistency Criteria
                  </span>
                  <div className="grid grid-cols-1 gap-1.5 text-[11px]">
                    {[
                      { name: 'Product cut-out quality', desc: 'No visible artefacts, clean edges', score: visual.quality_report.composite.cutout_quality_score ?? 10 },
                      { name: 'Lighting consistency', desc: 'Product and background share same lighting direction', score: visual.quality_report.composite.lighting_consistency_score ?? 10 },
                      { name: 'Shadow realism', desc: 'Soft, coherent shadow anchors product', score: visual.quality_report.composite.shadow_realism_score ?? 10 },
                      { name: 'Perspective consistency', desc: 'All elements share believable viewpoint', score: visual.quality_report.composite.perspective_consistency_score ?? 10 },
                      { name: 'Packaging fidelity', desc: 'Packaging matches real product', score: visual.quality_report.composite.packaging_fidelity_score ?? 10 },
                      { name: 'Text accuracy', desc: 'No hallucinated text or spelling errors', score: visual.quality_report.composite.text_accuracy_score ?? 10 },
                      { name: 'Brand compliance', desc: 'Correct logo, colours, fonts, and mandatory badges', score: visual.quality_report.composite.brand_compliance_score ?? 10 },
                    ].map((item) => (
                      <div key={item.name} className="flex items-center justify-between bg-surface-1 px-2 py-1 rounded border border-line/40">
                        <div>
                          <span className="font-medium text-fg">{item.name}</span>
                          <span className="text-fg-subtle ml-1.5 text-[10px]">({item.desc})</span>
                        </div>
                        <span className={`font-mono text-xs font-bold ${item.score >= 8 ? 'text-emerald-500' : item.score >= 6 ? 'text-amber-500' : 'text-rose-500'}`}>
                          {item.score}/10
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                {visual.quality_report.composite.issues.length > 0 && (
                  <div className="pt-2 border-t border-line/60">
                    <span className="text-[11px] font-semibold text-rose-400 block mb-1">
                      Detected Issues
                    </span>
                    <ul className="list-disc pl-4 text-[11px] text-fg-muted space-y-0.5">
                      {visual.quality_report.composite.issues.map((issue) => (
                        <li key={issue}>{issue}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </li>
            )}
            {visual.product_anchor_bbox && (
              <li className="rounded-lg border border-line bg-surface-2 p-2.5 text-fg-muted">
                <span className="font-bold text-fg">Packshot anchor</span> —{' '}
                {(visual.product_anchor_bbox.width * 100).toFixed(0)}% ×{' '}
                {(visual.product_anchor_bbox.height * 100).toFixed(0)}% of frame at{' '}
                {(visual.product_anchor_bbox.x * 100).toFixed(0)}%,{' '}
                {(visual.product_anchor_bbox.y * 100).toFixed(0)}%
                {visual.quality_report.anchor_source && ` · ${visual.quality_report.anchor_source}`}
              </li>
            )}
          </ul>
        </Disclosure>
      )}

      {visual.composition_prompt && (
        <Disclosure title="Composition prompt">
          <pre className="scrollbar-slim max-h-80 overflow-auto rounded-xl bg-studio p-3.5 font-mono text-[11px] leading-relaxed whitespace-pre-wrap text-studio-fg">
            {visual.composition_prompt}
          </pre>
        </Disclosure>
      )}
    </div>
  )

  return (
    <div className="space-y-5">
      <Lightbox
        isOpen={Boolean(lightbox)}
        onClose={() => setLightbox(null)}
        src={lightbox?.src ?? ''}
        title={lightbox?.title}
      />

      <Modal
        isOpen={editingBriefText}
        onClose={() => setEditingBriefText(false)}
        title="Tweak the original brief"
        description="Re-submitting resets the downstream stages so the brief is refined and extracted fresh."
      >
        <div className="space-y-4">
          <SegmentedControl
            size="sm"
            value={editorTab}
            onChange={setEditorTab}
            options={[
              { value: 'write', label: 'Write' },
              { value: 'preview', label: 'Preview' },
            ]}
          />
          {editorTab === 'write' ? (
            <Textarea
              rows={7}
              autoFocus
              value={editedRawText}
              onChange={(e) => setEditedRawText(e.target.value)}
            />
          ) : (
            <div className="min-h-[11rem] rounded-xl border border-line bg-surface-2 p-3 text-fg">
              {editedRawText.trim() ? (
                <Markdown source={editedRawText} />
              ) : (
                <p className="text-sm text-fg-subtle italic">Nothing to preview yet.</p>
              )}
            </div>
          )}
          <div className="flex justify-end gap-3 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => setEditingBriefText(false)}>
              Cancel
            </Button>
            <Button
              loading={busy === 'updateBrief'}
              disabled={!editedRawText.trim()}
              onClick={() =>
                run('updateBrief', async () => {
                  const updated = await api.createBrief(brandId, editedRawText.trim())
                  pendingId.current = updated.id
                  setBrief(updated)
                  setMatches([])
                  setVisual(null)
                  setAnswers({})
                  setError(null)
                  setView('brief')
                  setEditingBriefText(false)
                  navigate({ name: 'brief', briefId: updated.id })
                  // The re-submitted brief is a fresh draft: in auto mode carry it through
                  // the same chain the composer would have, rather than leaving it parked.
                  if (mode === 'auto') await pipelineFrom(updated)
                })
              }
            >
              Save & re-submit
            </Button>
          </div>
        </div>
      </Modal>

      {/* ------------------------------------------------------- pipeline rail */}
      <div className="flex flex-wrap items-center gap-3">
        <PipelineProgress stages={stages} className="min-w-0 flex-1" />
        <div className="flex shrink-0 flex-col gap-2">
          {visual?.scene_image_asset_id && (
            <SegmentedControl
              value={view}
              onChange={setView}
              options={[
                { value: 'brief', label: 'Brief', icon: <FileText className="size-3.5" /> },
                { value: 'artwork', label: 'Artwork', icon: <ImageIcon className="size-3.5" /> },
              ]}
            />
          )}
          <Button variant="ghost" size="sm" onClick={() => navigate({ name: 'brief' })}>
            <PenLine className="size-3.5" aria-hidden />
            New brief
          </Button>
        </div>
      </div>

      {error && (
        <Alert tone="danger" title="Something went wrong">
          {error}
        </Alert>
      )}

      {loadingBrief ? (
        <EmptyState title="Opening the campaign…" />
      ) : view === 'artwork' && visual ? (
        <div className="space-y-6">
          {composing && <ComposingPanel progress={visual.progress} />}
          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_24rem]">
            <div className="min-w-0">{!composing && artworkPanel}</div>
            <div className="space-y-5">
              {auditPanel}
              {!composing && renderPanel}
            </div>
          </div>
        </div>
      ) : (
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_24rem]">
          <div className="min-w-0">{briefPanel}</div>
          <div className="space-y-5 xl:sticky xl:top-28">
            {renderPanel}
            {!readyToRender && !composing && (
              <Card>
                <CardContent>
                  <EmptyState
                    icon={<Layers className="size-5" aria-hidden />}
                    title="No references matched yet"
                    className="border-0 bg-transparent px-0 py-2"
                  >
                    Once the brief is structured, the matching engine ranks this brand's past
                    visuals and the render controls appear here.
                  </EmptyState>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
