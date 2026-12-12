/**
 * The application shell: a fixed rail for navigation and brand context, a contextual top
 * bar, and one routed screen. Brand-level data (brands, products, reference counts) is
 * loaded once here and handed down, because both the brief workspace and the brand studio
 * need it and neither should be refetching it on a tab change.
 */

import {
  Images,
  Layers,
  Moon,
  PenLine,
  Sun,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Alert, Badge, Select, Skeleton, ToastProvider } from '@/components/ui'
import { api, type Brand, type Health, type Product, type ReferenceAsset } from '@/lib/api'
import { navigate, useRoute, type Route } from '@/lib/router'
import { useTheme } from '@/lib/theme'
import { cn } from '@/lib/utils'
import { BrandStudio } from '@/pages/BrandStudio'
import { BriefWorkspace } from '@/pages/BriefWorkspace'
import { Campaigns } from '@/pages/Campaigns'

const NAV = [
  { name: 'brief' as const, label: 'New brief', hint: 'Compose & generate', icon: PenLine },
  { name: 'campaigns' as const, label: 'Campaigns', hint: 'Everything generated', icon: Images },
  { name: 'brand' as const, label: 'Brand studio', hint: 'References, DNA, packshots', icon: Layers },
]

const TITLES: Record<Route['name'], { title: string; subtitle: string }> = {
  brief: {
    title: 'Campaign workspace',
    subtitle: 'One free-text brief in, one on-brand campaign visual out.',
  },
  campaigns: {
    title: 'Campaigns',
    subtitle: 'Every visual this studio has generated, with the brief behind it.',
  },
  brand: {
    title: 'Brand studio',
    subtitle: 'The reference library, the brand constants, and the real product packshots.',
  },
}

export default function App() {
  const route = useRoute()
  const { theme, toggle } = useTheme()

  const [brands, setBrands] = useState<Brand[]>([])
  const [brandId, setBrandId] = useState<string>('')
  const [products, setProducts] = useState<Product[]>([])
  const [references, setReferences] = useState<ReferenceAsset[]>([])
  const [health, setHealth] = useState<Health | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadBrands = useCallback(async () => {
    let list = await api.listBrands()
    if (list.length === 0) {
      // Auto-create Carrefour Romania if backend is unseeded
      const crf = await api.createBrand('Carrefour Romania')
      list = [crf]
    }
    setBrands(list)
    // Find Carrefour Romania or pick first
    const crfBrand = list.find((b) => b.name === 'Carrefour Romania') || list[0]
    setBrandId(crfBrand?.id || '')
  }, [])

  useEffect(() => {
    Promise.all([loadBrands(), api.health()])
      .then(([, h]) => setHealth(h))
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
      .finally(() => setLoading(false))
  }, [loadBrands])

  /** Brand-scoped supply side. The workspace shows it as readiness, the studio edits it. */
  const loadBrandData = useCallback(async () => {
    if (!brandId) return
    const [prods, refs] = await Promise.all([
      api.listProducts(brandId).catch(() => [] as Product[]),
      api.listReferences(brandId).catch(() => [] as ReferenceAsset[]),
    ])
    setProducts(prods)
    setReferences(refs)
  }, [brandId])

  useEffect(() => {
    void loadBrandData()
  }, [loadBrandData])

  const selectedBrand = brands.find((b) => b.id === brandId) || brands[0]
  const { title, subtitle } = TITLES[route.name]

  return (
    <ToastProvider>
      <div className="min-h-screen lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
        {/* ------------------------------------------------------------ rail */}
        <aside className="border-line bg-surface lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:border-r">
          <div className="flex items-center gap-3 border-b border-line px-5 py-4 lg:border-b-0">
            <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-white shadow-card ring-1 ring-line">
              <img src="/carrefour-logo.svg" alt="" className="h-6 w-auto" aria-hidden />
            </span>
            <div className="min-w-0">
              <p className="font-display text-[15px] leading-none font-extrabold tracking-tight text-fg">
                One&#8209;Brief
              </p>
              <p className="mt-1 text-[11px] font-medium text-fg-subtle">Campaign Visual Studio</p>
            </div>

            {/* Theme lives up here on mobile, where the rail's footer is not visible. */}
            <button
              type="button"
              onClick={toggle}
              aria-label="Toggle theme"
              className="ml-auto grid size-9 place-items-center rounded-lg text-fg-muted transition-colors hover:bg-surface-3 hover:text-fg lg:hidden"
            >
              {theme === 'dark' ? <Sun className="size-4.5" /> : <Moon className="size-4.5" />}
            </button>
          </div>

          <nav
            aria-label="Sections"
            className="scrollbar-slim flex gap-1 overflow-x-auto border-b border-line px-3 py-2 lg:mt-2 lg:flex-col lg:overflow-visible lg:border-b-0 lg:px-3 lg:py-0"
          >
            {NAV.map(({ name, label, hint, icon: Icon }) => {
              const active = route.name === name
              return (
                <button
                  key={name}
                  type="button"
                  onClick={() => navigate({ name } as Route)}
                  aria-current={active ? 'page' : undefined}
                  className={cn(
                    'group flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors lg:w-full',
                    active
                      ? 'bg-primary-soft text-primary-soft-fg'
                      : 'text-fg-muted hover:bg-surface-3 hover:text-fg',
                  )}
                >
                  <Icon
                    className={cn('size-4.5 shrink-0', active ? 'text-primary' : 'text-fg-subtle')}
                    aria-hidden
                  />
                  <span className="min-w-0">
                    <span className="block text-[13px] leading-tight font-bold whitespace-nowrap">
                      {label}
                    </span>
                    <span className="hidden text-[11px] leading-tight text-fg-subtle lg:block">
                      {hint}
                    </span>
                  </span>
                </button>
              )
            })}
          </nav>

          {/* ------------------------------------------- rail footer (desktop) */}
          <div className="mt-auto hidden flex-col gap-3 px-4 pb-4 lg:flex">
            <div className="rounded-xl border border-line bg-surface-2 p-3">
              <p className="text-[10px] font-bold tracking-[0.08em] text-fg-subtle uppercase">
                Brand
              </p>
              {brands.length > 1 ? (
                <Select
                  aria-label="Brand"
                  value={brandId}
                  onChange={(e) => setBrandId(e.target.value)}
                  className="mt-1.5 h-8 text-xs"
                >
                  {brands.map((brand) => (
                    <option key={brand.id} value={brand.id}>
                      {brand.name}
                    </option>
                  ))}
                </Select>
              ) : (
                <p className="mt-1 truncate text-[13px] font-bold text-fg">
                  {selectedBrand?.name ?? <Skeleton className="h-4 w-28" />}
                </p>
              )}
              {health && (
                <div className="mt-2.5 flex items-center gap-1.5 border-t border-line pt-2.5">
                  <span
                    className={cn(
                      'size-1.5 shrink-0 rounded-full',
                      health.gemini === 'live' ? 'animate-breathe bg-ok' : 'bg-warn',
                    )}
                  />
                  <span className="truncate text-[10px] font-medium text-fg-subtle">
                    {health.gemini === 'live' ? health.text_model : 'stub mode — no Gemini calls'}
                  </span>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={toggle}
              className="inline-flex items-center gap-2 rounded-lg px-2 py-1.5 text-[11px] font-semibold text-fg-subtle transition-colors hover:bg-surface-3 hover:text-fg"
            >
              {theme === 'dark' ? <Sun className="size-3.5" /> : <Moon className="size-3.5" />}
              {theme === 'dark' ? 'Light appearance' : 'Dark appearance'}
            </button>
          </div>
        </aside>

        {/* ------------------------------------------------------- main column */}
        <div className="flex min-w-0 flex-col">
          <header className="sticky top-0 z-30 border-b border-line bg-canvas/85 backdrop-blur-md">
            <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-4 gap-y-2 px-5 py-4 sm:px-8">
              <div className="min-w-0">
                <h1 className="font-display text-[22px] leading-tight font-extrabold tracking-[-0.02em] text-fg">
                  {title}
                </h1>
                <p className="mt-0.5 text-[13px] text-fg-muted">{subtitle}</p>
              </div>
              <div className="ml-auto flex items-center gap-2">
                {selectedBrand && (
                  <Badge tone="brand" className="h-7 px-2.5">
                    {selectedBrand.name}
                  </Badge>
                )}
                {health?.gemini === 'stub' && (
                  <Badge tone="warning" className="h-7 px-2.5" title="No Gemini calls are made">
                    Stub mode
                  </Badge>
                )}
              </div>
            </div>
          </header>

          <main className="mx-auto w-full max-w-[1400px] flex-1 px-5 py-6 sm:px-8 sm:py-8">
            {error && (
              <Alert tone="danger" title="Something went wrong" className="mb-6">
                {error}
              </Alert>
            )}

            {loading ? (
              <div className="grid gap-4">
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-64 w-full" />
              </div>
            ) : route.name === 'campaigns' ? (
              <Campaigns key={brandId} brandId={brandId} />
            ) : route.name === 'brand' ? (
              <BrandStudio key={brandId} brandId={brandId} onChange={loadBrandData} />
            ) : (
              // Keyed on the brand alone. Putting the brief id in the key remounts the
              // workspace the moment `navigate` writes a freshly created brief's id into the
              // URL — which happens in the middle of the auto pipeline, so the run that is
              // still refining and extracting ends up updating a component that no longer
              // exists and the screen stays parked on the refined text. Which brief is open
              // is the workspace's own URL-sync effect to handle, and it does.
              <BriefWorkspace
                key={brandId}
                brandId={brandId}
                briefId={route.briefId}
                products={products}
                references={references}
                onProductsChanged={loadBrandData}
              />
            )}
          </main>
        </div>
      </div>
    </ToastProvider>
  )
}
