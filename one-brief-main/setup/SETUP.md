# One-Brief — Setup & Architecture

Carrefour campaign-visual generator: a marketer submits a free-text brief and gets back a finished
campaign visual, built from the brand's own past creative and real product packshots — not a
generic AI image.

This document is the blueprint for scaffolding `app/`. It covers the base stack (FastAPI + uv +
React) and the 8-stage AI pipeline design. Every model ID below was verified live against Google's
docs/changelog/DeepMind blog on 2026-07-25 — re-check `ai.google.dev/gemini-api/docs/changelog`
before relying on this doc much later, this space moves fast.

---

## 1. Overview

```text
┌─────────────────────────────┐        ┌──────────────────────────────────────────┐
│   React (Vite build) SPA    │  HTTP  │              FastAPI (uv)                 │
│   served as static files    │◄──────►│  /api/*  routers  (mounted first)         │
│   mounted at "/"             │        │  /       StaticFiles(html=True) (last)    │
└─────────────────────────────┘        │                                            │
                                        │  services/                                │
                                        │   gemini_text.py      (refine, extract)   │
                                        │   gemini_vision.py    (technique, DNA)    │
                                        │   gemini_embed.py     (matching)          │
                                        │   gemini_image.py     (scene compose)     │
                                        │   compositing.py      (Pillow packshot)   │
                                        └───────────────┬────────────────────────────┘
                                                         │
                              ┌──────────────────────────┼───────────────────────────┐
                              ▼                          ▼                           ▼
                    Postgres + pgvector        Object storage (S3/GCS/MinIO)   Gemini API
                    (Brief, BriefExtraction,    (uploaded references,
                     ReferenceAsset, BrandDNA,   packshots, generated
                     Product, GeneratedVisual)   scenes, final visuals)
```

One FastAPI process serves both the API and the built SPA, per the
[FastAPI "Serve a Frontend" tutorial](https://fastapi.tiangolo.com/tutorial/frontend/#serve-a-frontend).

---

## 2. Tech stack

| Layer | Choice |
| --- | --- |
| Backend framework | FastAPI |
| Backend package/env manager | uv |
| ASGI server | uvicorn |
| Gemini SDK | `google-genai` (the current SDK — **not** the deprecated `google-generativeai`) |
| Settings | pydantic-settings |
| Database | SQLite (dev default) → Postgres + `pgvector` (scale) — see §7 |
| ORM | SQLModel |
| Object storage | local filesystem (dev) → S3 or GCS-compatible (prod) |
| Image compositing | Pillow |
| Frontend build | Vite + React + TypeScript |
| Styling | Tailwind CSS + shadcn/ui |
| Typography | Google Fonts (self-hosted via `@fontsource`) |

---

## 3. Prerequisites

- [uv](https://docs.astral.sh/uv/) installed
- Node.js LTS (via nvm/fnm)
- Postgres 16+ with the `pgvector` extension available
- A Gemini API key (`GEMINI_API_KEY`) from [Google AI Studio](https://ai.google.dev)

---

## 4. Model choice (verified 2026-07-25)

| Purpose | Model ID | Notes |
| --- | --- | --- |
| Text generation / refinement / extraction / vision understanding | `gemini-3.6-flash` | Released 2026-07-21, current workhorse model — cheaper & more token-efficient than 3.5 Flash |
| Every image the app makes — layout composition, touch-up, packshot stand-in | `models/gemini-3.1-flash-image` | "Nano Banana 2", GA 2026-05-28. One model for all three: a second one is a second answer to "what drew this?", which is the first question asked of a bad frame. Probed 2026-07-26 — takes the `models/` prefix, 1K/2K/4K, `thinking_level`, and every shipped aspect ratio |
| Embeddings (matching engine) | `gemini-embedding-2` | Natively multimodal (text + image in one space), replaces text-only `gemini-embedding-001` |

Keep every model ID in `Settings` (env vars), never hardcoded — swap them without a code change as
Google ships new versions. Add a `use_stub_gemini` flag alongside them (see §15): every service
checks one property, so the whole pipeline runs offline without a key.

```python
# app/backend/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    gemini_api_key: str
    gemini_text_model: str = "gemini-3.6-flash"
    gemini_image_model: str = "models/gemini-3.1-flash-image"
    gemini_embedding_model: str = "gemini-embedding-2"
    database_url: str
    object_storage_bucket: str

settings = Settings()  # reads from .env
```

---

## 5. Data model

```python
# app/backend/models/core.py  (SQLModel, simplified)

class Brand(SQLModel, table=True):
    id: UUID
    name: str

class Brief(SQLModel, table=True):
    id: UUID
    brand_id: UUID
    raw_text: str
    refined_text: str | None = None
    status: str  # draft -> refined -> extracted -> needs_input -> ready -> matched -> composed -> final

class BriefExtraction(SQLModel, table=True):
    brief_id: UUID  # 1:1 with Brief
    objective: str | None
    offer_mechanic: str | None
    products: list[str]          # Product ids/names referenced by the brief
    audience: str | None
    tone: str | None
    mandatory_elements: list[str]
    format: str | None
    channel: str | None
    cta: str | None
    language: str | None
    open_questions: list[str]    # unresolved fields surfaced to the marketer, never guessed

class Product(SQLModel, table=True):
    id: UUID
    brand_id: UUID
    name: str
    packshot_asset_id: UUID      # full-quality upload, stage 8

class ReferenceAsset(SQLModel, table=True):
    id: UUID
    brand_id: UUID
    image_asset_id: UUID
    layout_archetype: str
    visual_hierarchy: str
    background_treatment: str    # gradient type, direction, highlight position
    colour_role_distribution: str
    typographic_treatment: str
    headline_treatment: str      # line count, size mix, rotation angle
    product_placement: str
    discount_badge_handling: str
    price_lockup: str            # how many prices, labels, currency/decimal setting
    date_and_legal: str          # validity range, origin/quality statements
    footer_treatment: str
    copy_density: str
    embedding: list[float]       # pgvector column, from gemini-embedding-2

class BrandDNA(SQLModel, table=True):
    brand_id: UUID
    palette: str
    background_system: str
    logo_lockups: str            # which lockup is used at which format
    logo_usage: str
    clear_space: str
    type_system: str
    headline_system: str         # standard casing, rotation, emphasis distribution
    price_lockup_rules: str
    loyalty_badge: str
    mandatory_footer: str        # verbatim; appears on every asset
    recurring_visual_devices: str
    tone_of_voice: str
    language: str | None
    locked: bool                 # a human signed these off; extraction must not overwrite
    version: int                 # bumped as more reference assets are folded in

class GeneratedVisual(SQLModel, table=True):
    id: UUID
    brief_id: UUID
    matched_reference_ids: list[UUID]
    scene_image_asset_id: UUID       # stage 7a output (no product yet)
    product_anchor_bbox: str         # stage 7b predicted placement
    final_image_asset_id: UUID       # stage 7b output, packshot composited in
```

`ReferenceAsset` (stage 4, "what's allowed to vary") and `BrandDNA` (stage 5, "what must stay
fixed") are deliberately separate tables from separate extraction passes over the same uploads.

**Make the technique fields granular, and name the devices.** The instinct is to have a
`layout` field and a `typography` field. Real retail promo creative defeats that: a Carrefour
promo carries a dual price lockup (full price above members' price, rule-separated, currency
and decimals as a small stack), a loyalty badge, a validity date range, an origin/quality
line, a headline rotated a few degrees with deliberately mixed line sizes, and a persistent
app-download footer. Each of those is an independent decision the composition stage has to
rebuild, so each gets its own field — and the extraction prompt asks for it by name. Prompts
that ask for "layout and colours" return adjectives; prompts that ask "how many prices are
shown, how are they labelled, and what separates them" return something reusable.

**Let a human lock Brand DNA.** Extraction is a starting point, not an authority. A wrong
palette or logo rule is reproduced into every visual the brand ever generates, so expose a
`PUT` to set the constants by hand and a `locked` flag that makes background re-extraction
skip the brand. Same for per-asset technique: a `PATCH` that corrects a reference must
re-embed it, or the matching engine goes on ranking with the values you just replaced.

---

## 6. Gemini integration per pipeline stage

The eight stages, and where each one lives:

| # | Stage | Model | Endpoint | Writes |
| --- | --- | --- | --- | --- |
| 1 | Brief input | — | `POST /api/briefs` | `Brief.raw_text` |
| 2 | Refinement | `gemini-3.6-flash` | `POST /api/briefs/{id}/refine` | `Brief.refined_text` |
| 3 | Structured extraction | `gemini-3.6-flash` (structured output) | `POST /api/briefs/{id}/extract` | `BriefExtraction` |
| 4 | Reference library | `gemini-3.6-flash` (multimodal) | `POST /api/brands/{id}/references` | `ReferenceAsset` |
| 5 | Brand DNA | `gemini-3.6-flash` (multimodal) | same upload, second pass | `BrandDNA` |
| 6 | Matching engine | `gemini-embedding-2` + pgvector | `POST /api/briefs/{id}/match` | `GeneratedVisual.matched_reference_ids` |
| 7 | Composition | `models/gemini-3.1-flash-image` | `POST /api/briefs/{id}/compose` | `GeneratedVisual.scene_image_asset_id` |
| 8 | Product imagery | Pillow (+ optional touch-up) | same compose call, second phase | `GeneratedVisual.final_image_asset_id` |

Stages 4 and 5 run as two separate passes over the same upload — one extracts what may vary, the
other what must stay fixed. Stages 7 and 8 are two phases of one composition call: generate the
scene, then paste the real packshot into it.

> **Since implementation.** Three stages were added once the pipeline was producing real
> artwork, each in response to a defect the design had not anticipated. **6b, the copy deck**
> (`gemini-3.6-flash`, structured output, written into `GeneratedVisual.copy_deck`): asked to
> write its own Romanian, the image model dropped diacritics and invented prices and legal
> lines, so every string is now decided by the text model first and stage 7 only sets type it
> has been handed. **7c, layout pre-flight**: stage 7 is checked against the copy deck and the
> empty product region before compositing, and re-rendered against the findings, because both
> of the defects that actually recur are visible in the bare layout and fixed by rendering it
> again. **9, composite pre-flight**: the finished artwork is checked for seams, duplicate
> products and grounding, and the result reported rather than acted on.
>
> Two things also moved out of the model's hands. Where the product goes is decided in
> `services/layout.py`, stated to the image model and handed to the compositor, with the
> stage-7b vision call demoted to a correction that is ignored when it disagrees implausibly —
> two independent guesses in series was one too many. And packshots are keyed by
> `services/cutout.py` on upload; a photo crop composited with its own backdrop still attached
> was the single most obvious defect in the early output. See `app/README.md`.

All snippets use the current `google-genai` SDK: `from google import genai`,
`client = genai.Client()`, never the deprecated `google-generativeai`.

### Stage 2 — Refinement (clarity only, never scope)

```python
from google import genai
from google.genai import types

client = genai.Client()

REFINE_SYSTEM_PROMPT = (
    "You improve clarity and completeness of a marketing brief. "
    "Fix grammar, resolve ambiguity, add missing context that is implied but unstated. "
    "Never change the brief's scope, direction, offer, or intent. "
    "If something is genuinely unclear, leave it as-is rather than inventing detail."
)

response = client.models.generate_content(
    model=settings.gemini_text_model,
    contents=brief.raw_text,
    config=types.GenerateContentConfig(system_instruction=REFINE_SYSTEM_PROMPT, temperature=0.2),
)
brief.refined_text = response.text
```

### Stage 3 — Structured extraction (never invent, ask instead)

```python
from pydantic import BaseModel

class BriefExtractionSchema(BaseModel):
    objective: str | None
    offer_mechanic: str | None
    products: list[str]
    audience: str | None
    tone: str | None
    mandatory_elements: list[str]
    format: str | None
    channel: str | None
    cta: str | None
    language: str | None
    open_questions: list[str]

EXTRACT_PROMPT = (
    "Extract a complete structured campaign brief from the text below. "
    "If a field cannot be determined from the text, set it to null and add a specific "
    "question about it to open_questions. Never invent or guess a value."
)

response = client.models.generate_content(
    model=settings.gemini_text_model,
    contents=f"{EXTRACT_PROMPT}\n\n{brief.refined_text}",
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=BriefExtractionSchema,
    ),
)
extraction = BriefExtractionSchema.model_validate_json(response.text)
brief.status = "needs_input" if extraction.open_questions else "ready"
```

### Stage 4 — Reference technique extraction (per uploaded asset)

```python
class ReferenceTechniqueSchema(BaseModel):
    layout_archetype: str
    visual_hierarchy: str
    colour_role_distribution: str
    typographic_treatment: str
    product_placement: str
    discount_badge_handling: str
    copy_density: str

response = client.models.generate_content(
    model=settings.gemini_text_model,
    contents=[uploaded_image, "Analyze the structural/creative technique used in this visual."],
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ReferenceTechniqueSchema,
    ),
)
```

### Stage 5 — Brand DNA extraction (aggregated per brand)

Same shape as stage 4 but a different schema/prompt focused on brand constants (`palette`,
`logo_usage`, `clear_space`, `type_system`, `tone_of_voice`, `recurring_visual_devices`), and the
result is **merged** into the brand's single `BrandDNA` row (not stored per-asset) — each new
upload either confirms existing constants or refines them; bump `version` on change.

### Matching embeddings

```python
result = client.models.embed_content(
    model=settings.gemini_embedding_model,
    contents=f"task: search result | {reference_asset_metadata_as_text}",
    config=types.EmbedContentConfig(output_dimensionality=768),
)
[embedding] = result.embeddings
reference_asset.embedding = embedding.values
```

Two notes on `gemini-embedding-2`:

- Task type is expressed **in the prompt** (`"task: search result | ..."` for stored assets,
  `"task: search query | ..."` for the brief's requirements), not via a `task_type` parameter.
- Default output is 3072 dimensions; `output_dimensionality` trims it. Whatever you pick must match
  the `pgvector` column width in the migration.

### Stage 7a — Scene composition (multi-reference image generation)

Image generation uses the **Interactions API** (`client.interactions.create`) — not
`generate_content` and not the older `generate_images`.

```python
import base64

prompt = build_composition_prompt(extraction, brand_dna)  # encodes objective, tone, mandatory
                                                            # elements, and instructs: leave the
                                                            # product area as a marked empty slot

interaction = client.interactions.create(
    model=settings.gemini_image_model,   # ≤14 reference images total
    input=[
        {"type": "text", "text": prompt},
        {"type": "image", "data": b64(brand_logo_image), "mime_type": "image/png"},
        *[{"type": "image", "data": b64(img), "mime_type": "image/png"}
          for img in matched_reference_images],
    ],
    response_format={"type": "image", "aspect_ratio": aspect_for(extraction.format), "image_size": "2K"},
    generation_config={"thinking_level": "high"},
)
scene_image_bytes = base64.b64decode(interaction.output_image.data)
```

Cap the reference images at 13 (14 minus the logo) when building `input`, and drive `aspect_ratio`
off the brief's `format` field rather than hardcoding it.

### Stage 7b — Product placement (real packshot, pixel-exact)

```python
class AnchorSchema(BaseModel):
    x: float
    y: float
    width: float
    height: float

anchor_response = client.models.generate_content(
    model=settings.gemini_text_model,
    contents=[scene_image, "Return the bounding box where the product packshot should be placed."],
    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=AnchorSchema),
)
anchor = AnchorSchema.model_validate_json(anchor_response.text)

# app/backend/services/compositing.py — deterministic, no regeneration of the product
final_image = composite_packshot(scene_image, packshot_image, anchor)  # Pillow: resize + paste

# optional: cheap touch-up pass for shadow/lighting continuity only — never re-renders the
# packshot itself, only blends its edges into the scene
touched_up = client.interactions.create(
    model=settings.gemini_image_model,
    input=[
        {"type": "text", "text": "Blend lighting and add a soft contact shadow under the product only."},
        {"type": "image", "data": b64(final_image), "mime_type": "image/png"},
    ],
)
```

Keep the touch-up pass optional and behind a flag: it re-renders the whole frame, so it can only be
trusted while the product region visibly survives it. If brand/legal require a guaranteed-identical
packshot, ship without it — the Pillow paste alone is the pixel-exact path.

---

## 7. Matching engine design

- Scope every query to `brand_id`.
- Rank by cosine similarity between the `BriefExtraction` requirement embedding and each
  `ReferenceAsset.embedding`.
- Boost exact `format`/`channel` matches — as a **ranking boost, not a hard filter**, so a much
  stronger match in the wrong format still beats a weak match in the right one.
- Record which asset supplied which element (layout from asset A, colour treatment from asset B)
  so the composition prompt states the exact technique per element, and the marketer can see the
  provenance of every decision.

**Start on SQLite, move to pgvector when the library grows.** Store embeddings in a JSON column
and brute-force cosine similarity in Python: for a per-brand library of tens to low hundreds of
assets that is sub-millisecond, and it means the app runs with no external services at all — a
real advantage for a tool being demoed to stakeholders. Keep the ranking function's signature
independent of storage so the swap is contained:

```python
# Phase 1 — runs anywhere
def rank_references(query_embedding, assets, extraction, limit=10) -> list[Match]: ...
```

```sql
-- Phase 2 — same inputs and outputs, index-backed
SELECT * FROM referenceasset
WHERE brand_id = :brand_id
ORDER BY embedding <=> :brief_requirement_embedding
LIMIT 10;
```

Moving over means: make `embedding` a `Vector(EMBEDDING_DIMENSIONS)` column, add `asyncpg` +
`pgvector`, and point `DATABASE_URL` at Postgres. Nothing above the ranking function changes.

---

## 8. Async orchestration

Each pipeline stage is its own API call, keyed off `Brief.status` as a simple state machine —
MVP-friendly, no separate orchestrator needed at this scale:

- Fast stages (refine, extract) can run synchronously in the request.
- Slow stages (per-asset analysis, stage 7 composition) run via FastAPI `BackgroundTasks`; the
  frontend polls `GET /api/briefs/{id}` for status until it advances.
- Upgrade path: once retries, observability, or horizontal scale matter, move background stages to
  `arq` or Celery+Redis without changing the state machine or API shape.

---

## 9. Backend setup with uv

```bash
cd one-brief/app
uv init backend && cd backend
uv add fastapi "uvicorn[standard]" google-genai pydantic-settings sqlmodel \
       aiosqlite greenlet pillow python-multipart
uv add --dev pytest pytest-asyncio httpx ruff
```

Two dependencies that are easy to miss:

- **`greenlet`** — SQLAlchemy's async engine fails at runtime without it, and it is not pulled
  in automatically.
- **`aiosqlite`** — the async SQLite driver. Add `asyncpg` + `pgvector` instead (or as well)
  when moving to Postgres; `DATABASE_URL` selects between them.

Suggested layout:

```text
app/backend/
  main.py
  core/config.py
  api/
    routes_briefs.py
    routes_reference_library.py
    routes_products.py
  services/
    gemini_text.py
    gemini_vision.py
    gemini_embed.py
    gemini_image.py
    compositing.py
  models/core.py
  static/            # Vite build output copied here for prod serving
```

---

## 10. FastAPI — serving the frontend

Following the [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/frontend/#serve-a-frontend)
pattern exactly: API routers mounted **first**, the SPA catch-all mounted **last** so it never
shadows `/api/*`.

```python
# app/backend/main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.backend.api import routes_briefs, routes_reference_library, routes_products

app = FastAPI()

app.include_router(routes_briefs.router, prefix="/api")
app.include_router(routes_reference_library.router, prefix="/api")
app.include_router(routes_products.router, prefix="/api")

# dev-only CORS for the Vite dev server — remove/guard behind settings.env == "development"
if settings.env == "development":
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

app.mount("/", SPAStaticFiles(directory="static", html=True), name="static")
```

`html=True` alone is **not** enough for a client-side router: it serves `index.html` for
directory paths, but a deep route like `/briefs/abc` still 404s on a hard refresh. Subclass
`StaticFiles` to fall back to `index.html`, while leaving `/api` alone so a genuine API 404
stays a 404 instead of quietly returning the SPA shell:

```python
class SPAStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api"):
                return FileResponse(Path(self.directory) / "index.html")
            raise
```

Worth a test each way — that `/api/health` still resolves, that `/api/nonsense` returns 404 and
not HTML, and that `/some/spa/route` returns the app.

Point Vite's `build.outDir` at `../backend/static` so `npm run build` lands the SPA where
FastAPI serves it, with no copy step.

---

## 11. Frontend setup

```bash
cd one-brief/app
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install -D tailwindcss @tailwindcss/vite
npm install clsx tailwind-merge lucide-react
npm install @fontsource-variable/inter @fontsource/archivo  # self-hosted Google Fonts
```

**Tailwind v4 is CSS-first** — there is no `tailwind.config.js` to generate and no
`npx tailwindcss init`. Register the Vite plugin, then declare the design tokens in CSS:

```ts
// vite.config.ts
import tailwindcss from '@tailwindcss/vite'
export default defineConfig({ plugins: [react(), tailwindcss()] })
```

```css
/* src/index.css */
@import 'tailwindcss';
@import '@fontsource-variable/inter';
@import '@fontsource/archivo/700.css';

@theme {
  --font-sans: 'Inter Variable', ui-sans-serif, system-ui, sans-serif;
  --font-display: 'Archivo', ui-sans-serif, sans-serif;
  --color-brand-600: #004e9f; /* Carrefour blue */
  --color-accent-500: #e30613; /* Carrefour red */
}
```

Every `@theme` token becomes a utility automatically (`bg-brand-600`, `font-display`, …).

On **shadcn/ui**: `npx shadcn@latest init` is interactive and writes a v3-style config. Since
the component set needed here is small, hand-roll the primitives instead — same approach
shadcn takes (components you own, styled with utilities and variant maps) in a single
`src/components/ui/index.tsx`, with `cn()` from `clsx` + `tailwind-merge`.

Pages (`frontend/src/pages/`) — three, not seven. The stages aren't independent screens; they're
one flow with approval gates, and splitting them across routes would hide the pipeline's shape:

- **BriefWorkspace** (stages 1, 2, 3, 6, 7, 8) — the brief's journey through compose → review →
  artwork. Every stage is still its own API call, because the marketer must approve the refined
  text and resolve open questions before anything is rendered, but the default action chains
  refine → extract → match and stops only where they are genuinely needed. Step-by-step mode
  runs each stage by hand, which is also how the pipeline is demonstrated.
- **BrandStudio** (stages 4, 5, and the stage-8 packshot library) — reference library and Brand
  DNA shown side by side, since the whole point of the split is *varies* vs *fixed*, and seeing
  them together is what makes that legible.
- **Campaigns** — everything generated, at the aspect ratio each visual was briefed at, opening
  back into the workspace by URL.

Routing is a 40-line hash router (`lib/router.ts`), not a dependency: `#/brief/:id` is what lets
the gallery hand a past campaign back to the workspace and survive a reload.

Three UI details that carry the design constraints:

- A **stage rail** using the canonical stage numbers, so it agrees with the "Stage N" badge on
  each card. Stage 3's open-questions gate is a sub-step of 3, not a stage 4 — renumbering it
  would contradict the pipeline everywhere else. Its open-questions node reads the extraction,
  not the brief status, because a brief can be matched with questions still unanswered.
- **Composition reports its step.** Stages 6a–9 are one background job of most of a minute
  against the live models, so `GeneratedVisual.progress` carries `{step, label, index, total}`
  and the workspace shows the actual step — including "render 2 of 3" — instead of a spinner
  with a made-up duration.
- Undetermined fields render as **"not determined" in amber**, never as an empty gap. Stage 3's
  never-invent contract is only useful if the gap is visible.

`frontend/src/lib/api.ts` — a typed fetch client for `/api/*`, with types mirroring
`backend/schemas/api.py`.

---

## 12. Dev workflow

Two terminals:

```bash
# backend
cd one-brief/app/backend && uv run uvicorn main:app --reload --port 8000

# frontend
cd one-brief/app/frontend && npm run dev
```

`frontend/vite.config.ts` proxies `/api` to the backend, and builds straight into the dir
FastAPI serves:

```ts
export default defineConfig({
  server: { proxy: { '/api': 'http://localhost:8000' } },
  build: { outDir: '../backend/static', emptyOutDir: true },
})
```

---

## 13. Production build & serve

```bash
cd one-brief/app/frontend && npm run build   # outputs to ../backend/static
cd ../backend && uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

One process serves both the API and the SPA. No copy step — `build.outDir` already points there.

---

## 14. Docker

Multi-stage build:

1. `node:22-slim` stage — `npm ci && npm run build -- --outDir dist` in `frontend/`. The
   `--outDir` override is needed because `vite.config.ts` normally writes to
   `../backend/static`, which doesn't exist in that stage.
2. `python:3.12-slim` + `uv` stage — `uv sync --frozen --no-dev` (copy `pyproject.toml` and
   `uv.lock` before the source, so a code change doesn't reinstall dependencies), then copy the
   frontend's `dist/` in as `static/`. Runs as a non-root user, with `storage/` writable by it.

Pin the `ghcr.io/astral-sh/uv` tag rather than tracking `:latest`.

`docker-compose.yml` mounts a volume for `storage/` so uploads and generated visuals survive
restarts, and carries a commented-out `pgvector/pgvector:pg16` service for the Postgres move.

---

## 15. Testing & tooling

- Backend: `pytest` + `pytest-asyncio` (`asyncio_mode = "auto"`) + `httpx.AsyncClient` over
  `ASGITransport`.
- **Build a stub provider, not per-test mocks.** Each Gemini service checks one flag and
  delegates to `services/stub.py`, which returns exactly the shapes the real calls return —
  including a Pillow-drawn placeholder scene with a visibly reserved product slot. That buys
  three things a mock doesn't: the full pipeline is testable end-to-end with no API calls or
  spend, the app is demoable offline, and frontend work needs no key. Tests then assert on
  behaviour (is the ranking descending? did the packshot land inside the anchor box?) rather
  than on call arguments.
- Assert the constraints that matter, not just the happy path: that an underspecified brief
  yields nulls **and** questions rather than plausible guesses; that the composited output
  differs from the scene; that a tall packshot in a wide slot isn't stretched.
- Lint: `ruff` (backend), `oxlint` (frontend, ships with the Vite template). Note `ruff`'s
  `B008` fires on FastAPI's `File()`/`Form()`/`Depends()` defaults — that's the framework's
  idiom, so scope the ignore to `api/*` rather than disabling the rule.

---

## 16. Checklist — scaffolding `app/` from this doc

1. [x] `uv init` backend, add dependencies, set up `core/config.py` + `.env`
2. [x] Data model (Section 5) as SQLModel tables
3. [x] Vertical slice: Brief input → Stage 2 refine → Stage 3 extract → open-questions UI (fastest
   path to something demoable end-to-end)
4. [x] Reference library upload + Stage 4/5 extraction
5. [x] Matching engine (Section 7)
6. [x] Product upload (Stage 8) + `compositing.py`
7. [x] Stage 7a/7b composition pipeline
8. [x] Frontend pages wired to each stage, Tailwind + Google Fonts styling pass
9. [x] Dockerfile + compose
10. [ ] Run against the real Gemini API — everything so far is verified against the stub, so the
    live prompts (especially stage 7a's reserved-slot instruction and stage 7b's anchor
    detection) still need tuning on real output
11. [ ] Alembic migrations — `create_all` is fine on SQLite, not for a Postgres deployment
12. [ ] Move to Postgres + pgvector once a brand's library outgrows brute-force ranking
13. [ ] Background task upgrade (`arq`) once retries/observability on stages 4/5/7 matter
14. [ ] Auth — there is none; every brand is visible to every caller
