/** Typed client for the FastAPI backend. Types mirror `backend/schemas/api.py`. */

export type BriefStatus =
  | 'draft'
  | 'refined'
  | 'needs_input'
  | 'ready'
  | 'matched'
  | 'composing'
  | 'composed'
  | 'failed'

export interface Brand {
  id: string
  name: string
}

export interface Extraction {
  objective: string | null
  offer_mechanic: string | null
  products: string[]
  audience: string | null
  tone: string | null
  mandatory_elements: string[]
  format: string | null
  channel: string | null
  cta: string | null
  language: string | null
  open_questions: string[]
  answers: Record<string, string>
}

export interface Brief {
  id: string
  brand_id: string
  raw_text: string
  refined_text: string | null
  status: BriefStatus
  error: string | null
  extraction: Extraction | null
}

export interface ReferenceAsset {
  id: string
  brand_id: string
  image_asset_id: string
  filename: string | null
  layout_archetype: string | null
  visual_hierarchy: string | null
  background_treatment: string | null
  colour_role_distribution: string | null
  typographic_treatment: string | null
  headline_treatment: string | null
  product_placement: string | null
  discount_badge_handling: string | null
  price_lockup: string | null
  date_and_legal: string | null
  footer_treatment: string | null
  copy_density: string | null
  format: string | null
  channel: string | null
  analyzed: boolean
  error: string | null
}

export interface BrandDNA {
  brand_id: string
  palette: string | null
  background_system: string | null
  logo_lockups: string | null
  logo_usage: string | null
  clear_space: string | null
  type_system: string | null
  headline_system: string | null
  price_lockup_rules: string | null
  loyalty_badge: string | null
  mandatory_footer: string | null
  recurring_visual_devices: string | null
  tone_of_voice: string | null
  language: string | null
  logo_asset_id: string | null
  version: number
  source_asset_count: number
  locked: boolean
}

export interface PromoProduct {
  id: string
  name: string
  sku: string
  img_url: string
  price: number | null
  old_price: number | null
  discount_percent: string
  is_food: boolean
  is_bio: boolean
  made_in_romania: boolean
}

export interface Product {
  id: string
  brand_id: string
  name: string
  packshot_asset_id: string
  /** Set when keying the packshot found something that will show in the finished visual. */
  packshot_note: string | null
  /**
   * Where the app found the packshot when it sourced one itself. `carrefour_promotions` is
   * the retailer's own published photograph; `web_search` is a real photograph of
   * unverified provenance; `generated` is not a photograph at all. Null when uploaded.
   */
  packshot_source: 'carrefour_promotions' | 'web_search' | 'generated' | null
  packshot_origin: string | null
  packshot_is_photograph: boolean
  /**
   * The retailer's own figures for this product, from the weekly promotions feed. Empty
   * for an uploaded packshot. These expire: `promotion_end` is the last day they describe
   * the offer, and the backend re-reads the feed rather than typesetting a stale price.
   */
  promotion: Promotion | Record<string, never>
}

/** A row of the Carrefour weekly promotions feed, as the backend stores it. */
export interface Promotion {
  name: string | null
  sku: string | null
  ean: string | null
  price: number | null
  old_price: number | null
  discount: string | null
  currency: string | null
  promotion_start: string | null
  promotion_end: string | null
  /** True when the price applies only to Act For Good loyalty members. */
  is_afg: boolean | null
  /** How well the product name matched the feed row, 0-1. */
  match_score: number
  /** Which day's feed these figures came out of, ISO date. */
  captured_for: string
}

export interface Match {
  reference_id: string
  score: number
  contributes: string[]
  image_asset_id: string
  layout_archetype: string | null
}

/** Stage 6a — what the visual is about, decided before a word of it is written. */
export interface CampaignConcept {
  occasion: string
  insight: string
  hook: string
  headline_direction: string
  art_direction: string
  avoid: string
}

/** Stage 6b — the exact strings typeset onto the artwork, decided before it is rendered. */
export interface CopyDeck {
  headline_lines: string[]
  product_descriptor: string
  product_qualifier: string | null
  discount_figure: string | null
  price_full_label: string | null
  price_full_value: string | null
  price_member_label: string | null
  price_member_value: string | null
  loyalty_badge_text: string | null
  validity_line: string | null
  legal_line: string | null
  unit_price_line: string | null
  footer_line: string
  language: string
}

export interface QualityCheck {
  passed: boolean
  score: number
  cutout_quality_score?: number
  lighting_consistency_score?: number
  shadow_realism_score?: number
  perspective_consistency_score?: number
  packaging_fidelity_score?: number
  text_accuracy_score?: number
  brand_compliance_score?: number
  issues: string[]
  improvement_feedback: string | null
}

export interface QualityReport {
  scene_attempts?: { attempt: number; passed?: boolean; score?: number; issues?: string[] }[]
  anchor_source?: string
  composite?: QualityCheck
  packshot_source?: string | null
  packshot_is_photograph?: boolean
  promotion?: Promotion
  /** What this composition inherited from the references, as it was actually run. */
  technique?: { primary_reference_id?: string | null; elements?: string[] }
}

/**
 * Which step of composition is running. Stages 6a–9 are one background job that takes most
 * of a minute against real models, so it reports where it has got to rather than leaving the
 * workspace to spin and guess.
 */
export interface ComposeProgress {
  step: string
  label: string
  index: number
  total: number
  /**
   * The step keys this run is actually going to work through, in order. A composition with no
   * packshot to paste finishes at the layout, so `anchor`, `composite` and `preflight` are not
   * in it — counted against all six the bar stalled at 3 of 6 and then the job returned.
   * Absent on rows written by an older backend, in which case all of `COMPOSE_STEPS` applies.
   */
  steps?: string[]
}

/**
 * Sent as `product_id` to composite nothing and have the layout render the product itself —
 * the "Pure AI Hero Visual Staging" choice. Mirrors `pipeline.NO_PACKSHOT`. Distinct in meaning
 * from `NO_REFERENCE`, which happens to be the same literal for the reference picker.
 */
export const NO_PACKSHOT = '__none__'

export interface GeneratedVisual {
  id: string
  brief_id: string
  /** Which output format this visual is. One brief has one of these per format asked of it. */
  format: string | null
  matched_reference_ids: string[]
  match_provenance: Record<string, { reference_id: string; value: string }>
  match_scores: Record<string, number>
  concept: CampaignConcept | null
  copy_deck: CopyDeck | null
  scene_image_asset_id: string | null
  product_anchor_bbox: { x: number; y: number; width: number; height: number } | null
  final_image_asset_id: string | null
  composition_prompt: string | null
  quality_report: QualityReport | null
  progress: ComposeProgress | null
  status: string
  error: string | null
}

export interface Health {
  status: string
  gemini: 'live' | 'stub'
  text_model: string
  image_model: string
  touchup_enabled: boolean
}

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init)

  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      // Non-JSON error body — keep the status line.
    }
    throw new ApiError(detail, response.status)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

function json(body: unknown): RequestInit {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

export const assetUrl = (assetId: string) => `/api/assets/${assetId}`

export const api = {
  health: () => request<Health>('/health'),

  // --- Brands ---
  listBrands: () => request<Brand[]>('/brands'),
  createBrand: (name: string) => request<Brand>('/brands', json({ name })),

  // --- Stages 4 & 5: reference library and Brand DNA ---
  listReferences: (brandId: string) => request<ReferenceAsset[]>(`/brands/${brandId}/references`),
  uploadReferences: (brandId: string, files: File[]) => {
    const form = new FormData()
    files.forEach((file) => form.append('files', file))
    return request<ReferenceAsset[]>(`/brands/${brandId}/references`, {
      method: 'POST',
      body: form,
    })
  },
  deleteReference: (brandId: string, referenceId: string) =>
    request<void>(`/brands/${brandId}/references/${referenceId}`, { method: 'DELETE' }),
  updateReference: (brandId: string, referenceId: string, patch: Partial<ReferenceAsset>) =>
    request<ReferenceAsset>(`/brands/${brandId}/references/${referenceId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),
  getBrandDNA: (brandId: string) => request<BrandDNA>(`/brands/${brandId}/dna`),
  setBrandDNA: (brandId: string, patch: Partial<BrandDNA>) =>
    request<BrandDNA>(`/brands/${brandId}/dna`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),
  refreshBrandDNA: (brandId: string) =>
    request<{ status: string }>(`/brands/${brandId}/dna/refresh`, { method: 'POST' }),
  uploadLogo: (brandId: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<BrandDNA>(`/brands/${brandId}/dna/logo`, { method: 'PUT', body: form })
  },

  // --- Stage 8 supply: products ---
  listProducts: (brandId: string) => request<Product[]>(`/products?brand_id=${brandId}`),
  getPromotions: () => request<{ products: PromoProduct[] }>('/products/promotions'),
  createProduct: (brandId: string, name: string, file: File) => {
    const form = new FormData()
    form.append('brand_id', brandId)
    form.append('name', name)
    form.append('file', file)
    return request<Product>('/products', { method: 'POST', body: form })
  },
  /**
   * Let the backend find the packshot instead of being handed one: the Carrefour
   * promotions feed first (which also returns the real prices and validity window), then
   * the open web, then generation. Whatever it finds carries its provenance.
   */
  sourceProduct: (brandId: string, name: string) =>
    request<Product>('/products/source', json({ brand_id: brandId, name })),
  deleteProduct: (productId: string) =>
    request<void>(`/products/${productId}`, { method: 'DELETE' }),

  // --- Stages 1, 2, 3, 6, 7, 8: the brief pipeline ---
  listBriefs: (brandId?: string) =>
    request<Brief[]>(brandId ? `/briefs?brand_id=${brandId}` : '/briefs'),
  createBrief: (brandId: string, rawText: string) =>
    request<Brief>('/briefs', json({ brand_id: brandId, raw_text: rawText })),
  enhanceDraft: (rawText: string, selectedProducts?: any[], brandId?: string) =>
    request<{ enhanced_text: string }>('/briefs/enhance-draft', json({
      raw_text: rawText,
      selected_products: selectedProducts,
      brand_id: brandId,
    })),
  getBrief: (briefId: string) => request<Brief>(`/briefs/${briefId}`),
  /** Deletes the brief, its extraction, its visuals and the rendered PNGs. Not reversible. */
  deleteBrief: (briefId: string) => request<void>(`/briefs/${briefId}`, { method: 'DELETE' }),
  refineBrief: (briefId: string) => request<Brief>(`/briefs/${briefId}/refine`, { method: 'POST' }),
  extractBrief: (briefId: string) =>
    request<Brief>(`/briefs/${briefId}/extract`, { method: 'POST' }),
  answerQuestions: (briefId: string, answers: Record<string, string>) =>
    request<Brief>(`/briefs/${briefId}/answers`, json({ answers })),
  matchBrief: (briefId: string) => request<Match[]>(`/briefs/${briefId}/match`, { method: 'POST' }),
  composeBrief: (
    briefId: string,
    productId?: string,
    technique?: { primaryReferenceId?: string | null; elements?: string[] },
    outputFormats?: string[],
  ) =>
    request<GeneratedVisual>(
      `/briefs/${briefId}/compose`,
      json({
        product_id: productId ?? null,
        primary_reference_id: technique?.primaryReferenceId ?? null,
        elements: technique?.elements ?? null,
        formats: outputFormats?.length ? outputFormats : null,
      }),
    ),
  /** The brief's own format — the single-visual view the workspace is built around. */
  getVisual: (briefId: string) =>
    request<GeneratedVisual | null>(`/briefs/${briefId}/visual`),
  /** Every format this brief has been composed in, in the studio's own format order. */
  listVisuals: (briefId: string) =>
    request<GeneratedVisual[]>(`/briefs/${briefId}/visuals`),
}
