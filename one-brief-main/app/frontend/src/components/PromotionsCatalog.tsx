import React, { useEffect, useState } from 'react'
import {
  Tag,
  ChevronDown,
  ChevronUp,
  Search,
  Check,
  Plus,
  Package,
  AlertCircle,
  RefreshCw,
  Sparkles,
  Trash2,
  Filter,
  X,
} from 'lucide-react'
import { api, type PromoProduct } from '../lib/api'
import { useToast } from '../lib/toast'
import { Badge, Button, Card, Input } from './ui'

interface PromotionsCatalogProps {
  rawText: string
  onUpdateRawText: (newText: string) => void
  brandId?: string
}

type CategoryFilter = 'all' | 'food' | 'bio' | 'romania' | 'discounted'

export const PromotionsCatalog: React.FC<PromotionsCatalogProps> = ({
  rawText,
  onUpdateRawText,
  brandId,
}) => {
  const toast = useToast()
  const [promotions, setPromotions] = useState<PromoProduct[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [activeFilter, setActiveFilter] = useState<CategoryFilter>('all')
  const [expanded, setExpanded] = useState(false)
  const [enhancing, setEnhancing] = useState(false)
  const [enhanceError, setEnhanceError] = useState<string | null>(null)

  useEffect(() => {
    if (!expanded || promotions.length > 0) return
    setLoading(true)
    setError(null)
    api
      .getPromotions()
      .then((res) => setPromotions(res.products || []))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load catalog'))
      .finally(() => setLoading(false))
  }, [expanded, promotions.length])

  const isProductInBrief = (p: PromoProduct) => {
    if (!rawText) return false
    const lowerRaw = rawText.toLowerCase()
    const lowerName = p.name.toLowerCase()
    if (lowerRaw.includes(lowerName)) return true
    if (p.sku && lowerRaw.includes(p.sku.toLowerCase())) return true
    
    // Key phrase fallback (first 3 meaningful words)
    const words = lowerName.split(' ').filter((w) => w.length > 2)
    if (words.length >= 2) {
      const keyPhrase = words.slice(0, 3).join(' ')
      if (lowerRaw.includes(keyPhrase)) return true
    }
    return false
  }

  const selectedCount = promotions.filter((p) => isProductInBrief(p)).length

  const filtered = promotions.filter((p) => {
    // Search query filter
    const matchesSearch =
      p.name.toLowerCase().includes(query.toLowerCase()) ||
      p.sku.toLowerCase().includes(query.toLowerCase())
    if (!matchesSearch) return false

    // Category filter tab
    if (activeFilter === 'food') return p.is_food
    if (activeFilter === 'bio') return p.is_bio
    if (activeFilter === 'romania') return p.made_in_romania
    if (activeFilter === 'discounted') return Boolean(p.discount_percent)
    return true
  })

  const handleToggleProduct = (p: PromoProduct) => {
    const isAdded = isProductInBrief(p)
    if (isAdded) {
      const words = p.name.toLowerCase().split(' ').filter((w) => w.length > 2)
      const keyPhrase = words.slice(0, 3).join(' ')
      const lines = rawText.split('\n').filter((line) => {
        const l = line.toLowerCase()
        if (l.includes(p.name.toLowerCase())) return false
        if (p.sku && l.includes(p.sku.toLowerCase())) return false
        if (keyPhrase && l.includes(keyPhrase)) return false
        return true
      })
      onUpdateRawText(lines.join('\n').trim())
      toast('info', `Removed "${p.name}" from brief`)
    } else {
      let snippet = `Produs: ${p.name}`
      if (p.sku) snippet += ` [SKU: ${p.sku}]`
      if (p.price !== null) snippet += `, Preț: ${p.price} RON`
      if (p.old_price !== null) snippet += ` (Preț vechi: ${p.old_price} RON)`
      if (p.discount_percent) snippet += `, Reducere: ${p.discount_percent}`

      const updated = rawText.trim() ? `${rawText.trim()}\n${snippet}` : snippet
      onUpdateRawText(updated)
      toast('success', `Added "${p.name}" to brief`)
    }
  }

  const handleClearSelected = () => {
    const selectedProducts = promotions.filter((p) => isProductInBrief(p))
    let newText = rawText
    selectedProducts.forEach((p) => {
      const words = p.name.toLowerCase().split(' ').filter((w) => w.length > 2)
      const keyPhrase = words.slice(0, 3).join(' ')
      newText = newText
        .split('\n')
        .filter((line) => {
          const l = line.toLowerCase()
          if (l.includes(p.name.toLowerCase())) return false
          if (p.sku && l.includes(p.sku.toLowerCase())) return false
          if (keyPhrase && l.includes(keyPhrase)) return false
          return true
        })
        .join('\n')
    })
    onUpdateRawText(newText.trim())
    toast('info', `Cleared ${selectedProducts.length} catalog items from brief`)
  }

  const handleEnhanceWithGemini = async () => {
    if (!rawText.trim()) return
    const selectedProducts = promotions.filter((p) => isProductInBrief(p))
    setEnhancing(true)
    setEnhanceError(null)
    try {
      const res = await api.enhanceDraft(rawText, selectedProducts, brandId)
      onUpdateRawText(res.enhanced_text)
      toast('success', 'Gemini AI generated a professional brief with full product, brand & date context!')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Gemini enhancement failed'
      setEnhanceError(msg)
      toast('danger', msg)
    } finally {
      setEnhancing(false)
    }
  }

  return (
    <Card className="mb-6 overflow-hidden transition-all bg-surface border-line shadow-card">
      <button
        type="button"
        onClick={() => setExpanded(!expanded)}
        className="w-full px-5 py-4 flex items-center justify-between hover:bg-surface-2/60 transition-colors text-left group"
      >
        <div className="flex items-center gap-3.5">
          <div className="size-9 rounded-xl bg-primary-soft text-primary flex items-center justify-center shrink-0 shadow-sm group-hover:scale-105 transition-transform">
            <Tag className="size-4" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-display font-bold text-fg text-sm tracking-tight">
                Carrefour Active Weekly Catalog
              </h3>
              {promotions.length > 0 && (
                <Badge tone="brand" className="font-semibold">
                  {promotions.length} Live Offers
                </Badge>
              )}
              {selectedCount > 0 && (
                <Badge tone="success" className="font-bold animate-pulse">
                  {selectedCount} in Brief
                </Badge>
              )}
            </div>
            <p className="text-xs text-fg-muted mt-0.5">
              Select promotional offer items to inject directly into your campaign brief with visual thumbnails & pricing
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 text-xs font-bold text-primary group-hover:text-primary-hover transition-colors shrink-0">
          <span>{expanded ? 'Collapse Catalog' : 'Browse Catalog'}</span>
          {expanded ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
        </div>
      </button>

      {expanded && (
        <div className="p-5 border-t border-line bg-surface-2/30 animate-rise">
          {/* Gemini Flow Banner */}
          {selectedCount > 0 && (
            <div className="mb-5 p-4 rounded-xl border border-primary-ring/70 bg-gradient-to-r from-primary-soft/90 via-surface-2 to-primary-soft/50 shadow-glow flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 animate-fade">
              <div className="flex items-center gap-3">
                <div className="size-10 rounded-xl bg-primary text-white flex items-center justify-center shrink-0 shadow-sm animate-pulse">
                  <Sparkles className="size-5" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h4 className="text-sm font-bold text-fg">
                      Gemini AI Brief Improvement Flow
                    </h4>
                    <Badge tone="brand">{selectedCount} {selectedCount === 1 ? 'Product' : 'Products'} Selected</Badge>
                  </div>
                  <p className="text-xs text-fg-muted mt-0.5">
                    Automatically generate brand positioning, category visual staging, ad copy hooks, and offer mechanics for your selected product(s) using Gemini 3.6 Flash.
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0 w-full sm:w-auto justify-end">
                <Button
                  size="xs"
                  variant="ghost"
                  onClick={handleClearSelected}
                  className="text-fg-subtle hover:text-bad font-medium"
                  title="Clear selected products from brief"
                >
                  <X className="size-3.5" />
                  <span>Clear Selection</span>
                </Button>
                <Button
                  size="sm"
                  variant="primary"
                  loading={enhancing}
                  onClick={handleEnhanceWithGemini}
                  className="font-bold shadow-raised bg-gradient-to-r from-primary to-accent-500 hover:brightness-110 transition-all"
                >
                  <Sparkles className="size-4" />
                  <span>Improve Brief with Gemini Flow</span>
                </Button>
              </div>
            </div>
          )}

          {enhanceError && (
            <div className="mb-4 p-3 rounded-xl bg-bad-tint border border-bad-line text-bad text-xs flex items-center gap-2">
              <AlertCircle className="size-4 shrink-0" />
              <span>{enhanceError}</span>
            </div>
          )}

          {/* Controls & Filter Bar */}
          <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3 mb-4">
            <div className="relative flex-1 max-w-md">
              <Search className="size-4 absolute left-3 top-1/2 -translate-y-1/2 text-fg-subtle pointer-events-none" />
              <Input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search catalog by product name or SKU..."
                className="pl-9 text-xs"
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery('')}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-fg-subtle hover:text-fg text-xs"
                >
                  Clear
                </button>
              )}
            </div>

            {/* Category Filter Pills */}
            <div className="flex items-center gap-1.5 overflow-x-auto pb-1 md:pb-0 shrink-0">
              <Filter className="size-3.5 text-fg-subtle shrink-0 mr-1" />
              {(
                [
                  { id: 'all', label: 'All Items' },
                  { id: 'food', label: 'Meat & Food' },
                  { id: 'discounted', label: 'Discounted' },
                  { id: 'romania', label: '🇷🇴 Made in RO' },
                  { id: 'bio', label: '🌱 BIO' },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveFilter(tab.id)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                    activeFilter === tab.id
                      ? 'bg-primary text-white shadow-sm'
                      : 'bg-surface-2 text-fg-muted hover:bg-surface-3 hover:text-fg border border-line/60'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          {loading && (
            <div className="py-12 flex flex-col items-center justify-center gap-2.5 text-fg-muted text-sm">
              <RefreshCw className="size-5 animate-spin text-primary" />
              <span>Fetching live promotional product feed...</span>
            </div>
          )}

          {error && (
            <div className="p-4 rounded-xl bg-bad-tint border border-bad-line text-bad text-sm flex items-center gap-2">
              <AlertCircle className="size-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!loading && !error && filtered.length === 0 && (
            <div className="py-10 text-center text-fg-muted text-sm flex flex-col items-center gap-2">
              <Package className="size-8 text-fg-subtle stroke-[1.5]" />
              <span>No promotional items match your current filter or search query.</span>
            </div>
          )}

          {/* Product Grid */}
          {!loading && filtered.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 max-h-[480px] overflow-y-auto pr-1">
              {filtered.map((p) => {
                const isAdded = isProductInBrief(p)
                return (
                  <div
                    key={p.id}
                    className={`flex flex-col justify-between p-3.5 rounded-xl border transition-all duration-200 group ${
                      isAdded
                        ? 'border-ok/80 bg-ok-tint/40 ring-2 ring-ok/30 shadow-md'
                        : 'border-line bg-surface hover:border-primary-ring hover:shadow-card hover:-translate-y-0.5'
                    }`}
                  >
                    <div>
                      {/* Product Thumbnail Container */}
                      <div className="w-full h-36 mb-3 rounded-lg bg-white border border-line/60 p-2.5 flex items-center justify-center overflow-hidden relative shadow-inner">
                        {p.img_url ? (
                          <img
                            src={p.img_url}
                            alt={p.name}
                            className="max-h-full max-w-full object-contain group-hover:scale-108 transition-transform duration-300"
                            loading="lazy"
                          />
                        ) : (
                          <Package className="size-8 text-fg-subtle" />
                        )}

                        {/* Top Badges */}
                        {p.discount_percent && (
                          <Badge tone="danger" className="absolute top-2 right-2 shadow-card font-extrabold text-[11px] px-1.5 py-0.5">
                            {p.discount_percent}
                          </Badge>
                        )}
                        {p.is_bio && (
                          <Badge tone="success" className="absolute top-2 left-2 text-[10px] py-0 px-1.5 font-bold">
                            BIO
                          </Badge>
                        )}
                        {p.made_in_romania && (
                          <Badge tone="brand" className="absolute bottom-2 left-2 text-[10px] py-0 px-1.5">
                            🇷🇴 RO
                          </Badge>
                        )}
                      </div>

                      <div className="flex items-center justify-between gap-1 mb-1">
                        <span className="text-[10px] font-mono text-fg-subtle truncate">SKU: {p.sku}</span>
                        {isAdded && (
                          <span className="text-[10px] font-bold text-ok flex items-center gap-0.5 shrink-0">
                            <Check className="size-3" /> In Brief
                          </span>
                        )}
                      </div>

                      <h4 className="font-bold text-xs text-fg line-clamp-2 leading-snug mb-1.5 group-hover:text-primary transition-colors">
                        {p.name}
                      </h4>
                    </div>

                    {/* Price & Action Footer */}
                    <div className="mt-2 pt-2 border-t border-line/60 flex items-center justify-between gap-2">
                      <div className="flex flex-col">
                        {p.price !== null && (
                          <span className="text-sm font-extrabold text-ok tracking-tight leading-none">
                            {p.price.toFixed(2)} <span className="text-[10px] font-medium text-fg-muted">RON</span>
                          </span>
                        )}
                        {p.old_price !== null && (
                          <span className="text-[10px] text-fg-subtle line-through leading-tight mt-0.5">
                            {p.old_price.toFixed(2)} RON
                          </span>
                        )}
                      </div>

                      <Button
                        size="xs"
                        variant={isAdded ? 'primary' : 'secondary'}
                        onClick={() => handleToggleProduct(p)}
                        className={`font-bold transition-all ${
                          isAdded
                            ? 'bg-ok hover:bg-bad hover:border-bad text-white shadow-sm group/btn'
                            : 'hover:border-primary hover:text-primary'
                        }`}
                        title={isAdded ? 'Click to remove from brief' : 'Click to add to brief'}
                      >
                        {isAdded ? (
                          <>
                            <Check className="size-3 stroke-[3] group-hover/btn:hidden" />
                            <Trash2 className="size-3 hidden group-hover/btn:inline" />
                            <span className="group-hover/btn:hidden">Added</span>
                            <span className="hidden group-hover/btn:inline">Remove</span>
                          </>
                        ) : (
                          <>
                            <Plus className="size-3" />
                            <span>Add</span>
                          </>
                        )}
                      </Button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </Card>
  )
}
