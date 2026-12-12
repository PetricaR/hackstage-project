# Plan: Setup guide for "one-brief" — Carrefour AI campaign-visual generator

## Context

`one-brief` (under `crf-campaign-studio`) is greenfield — `app/` and `setup/` are empty, only an `Initial commit` + `.gitignore` exist. The goal is to design and document (not yet scaffold) an app that turns a marketer's free-text brief into a finished campaign visual, reusing the brand's own past creative as structural reference and real product packshots for accuracy. The deliverable of this task is one markdown blueprint at `one-brief/setup/SETUP.md` covering both the base FastAPI+React+uv setup and the full 8-stage AI pipeline design, so the team can scaffold `app/` from it later.

**The pipeline (as specified by the user):**
1. **Brief input** — marketer submits free-text brief.
2. **Refinement** — Gemini improves clarity/completeness only; must never change scope or direction.
3. **Structured extraction** — refined brief → complete structured brief (objective, offer mechanic, products, audience, tone, mandatory elements, format, channel, CTA, language); anything undeterminable is raised as an open question, never invented.
4. **Reference library** — marketer uploads past visuals in parallel; each is analyzed for structural technique (layout archetype, visual hierarchy, colour role distribution, typographic treatment, product placement, discount/badge handling, copy density).
5. **Brand DNA** — a separate extraction pass on the same uploads pulls brand constants (palette, logo usage/clear space, type system, tone of voice, recurring visual devices) — this must stay fixed across outputs, unlike the reference library which is allowed to vary.
6. **Matching engine** — for a given brief, ranks/selects the reference assets whose extracted elements best fit the brief's requirements.
7. **Composition** — assembles the visual from matched elements, constrained by Brand DNA.
8. **Product imagery** — sources real product packshots at full quality, composited into the final visual (not AI-approximated).

**Model choice (verified live, not from training knowledge — chub's `gemini/genai` doc was stale at March 2026):**
- Google released **Gemini 3.6 Flash** (`gemini-3.6-flash`) on 2026-07-21 — the current workhorse text/multimodal-understanding model, cheaper and more token-efficient than 3.5 Flash. Confirmed via [Google's changelog](https://ai.google.dev/gemini-api/docs/changelog) and [TechCrunch](https://techcrunch.com/2026/07/21/google-releases-three-new-gemini-models-but-no-3-5-pro/).
- **Gemini 3 Pro Image** (`gemini-3-pro-image`, "Nano Banana Pro") and **Gemini 3.1 Flash Image** (`gemini-3.1-flash-image`, "Nano Banana 2") both went GA 2026-05-28. Nano Banana Pro supports up to 14 reference images with brand/product consistency and reasoning-enhanced composition + legible text rendering — confirmed via [Google DeepMind](https://deepmind.google/models/gemini-image/pro/) and [blog.google](https://blog.google/innovation-and-ai/products/nano-banana-pro/). A cheaper `gemini-3.1-flash-lite-image` (GA 2026-06-30) exists for low-latency touch-ups.
- **`gemini-embedding-2`** (natively multimodal — text, image, video in one space) is the current embedding model, replacing text-only `gemini-embedding-001` — confirmed via [Google's blog](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-embedding-2/).
- All model IDs will be env-configurable in the design, not hardcoded, since this space moves fast.

**Composition/fidelity decision (user-selected):** Hybrid approach — Nano Banana Pro generates the background/scene/layout/copy from matched references + Brand DNA; the actual product packshot is then deterministically composited on top (Pillow, pasted at a model-predicted anchor/bounding box) so the shipped product imagery is pixel-exact, not regenerated.

## Deliverable

One file: `/Users/radanpetrica/PFA/crf-campaign-studio/one-brief/setup/SETUP.md`

## Document Outline

1. **Overview & architecture diagram** (ASCII) — React (Vite build) → static files served by FastAPI; API under `/api/*`; backend → Gemini (text, vision, embedding, image) + Postgres/pgvector + object storage.
2. **Tech stack table** — FastAPI, uvicorn, uv, `google-genai`, pydantic-settings, Postgres + `pgvector`, object storage (local/MinIO dev → S3/GCS prod), Vite, React, TypeScript, Tailwind, shadcn/ui, Google Fonts.
3. **Prerequisites** — uv, Node.js, Postgres (with pgvector extension), a Gemini API key.
4. **Data model** (the core of the design) — SQLModel/Pydantic entities:
   - `Brand` (id, name) — owns Brand DNA and the reference library
   - `Brief` (raw_text, refined_text, status: `draft→refined→extracted→needs_input→ready→matched→composed→final`)
   - `BriefExtraction` (objective, offer_mechanic, products[], audience, tone, mandatory_elements[], format, channel, cta, language, open_questions[]) — 1:1 with Brief
   - `Product` (brand_id, name, packshot_asset_id — full-quality upload, stage-8 supplier)
   - `ReferenceAsset` (brand_id, image, layout_archetype, visual_hierarchy, colour_role_distribution, typographic_treatment, product_placement, discount_badge_handling, copy_density, embedding vector) — stage 4
   - `BrandDNA` (brand_id, palette, logo_usage, clear_space, type_system, tone_of_voice, recurring_visual_devices, version) — stage 5, upserted/merged as more assets are analyzed
   - `GeneratedVisual` (brief_id, matched_reference_ids[], scene_image_asset_id, product_anchor_bbox, final_image_asset_id)
5. **Gemini integration per pipeline stage** — for each stage: model ID used, whether it's structured output (`response_schema` + Pydantic) or multi-image input, and the system-prompt constraint. Include real `google-genai` code snippets (verified SDK shape: `genai.Client()`, `client.models.generate_content(...)`, `types.GenerateContentConfig(response_schema=...)`, `client.models.generate_images(...)` / multi-image `contents=[img1, img2, ..., prompt]` for Nano Banana Pro).
   - Stage 2 (refine): `gemini-3.6-flash`, text-only, system instruction hard-constrains "correct clarity/fill gaps only, never change scope/direction/facts."
   - Stage 3 (extract): `gemini-3.6-flash` + `response_schema=BriefExtraction`, prompt instructs the model to leave a field `null` and add an `open_questions` entry rather than invent a value.
   - Stage 4 (reference technique) & Stage 5 (Brand DNA): two separate `gemini-3.6-flash` multimodal calls per uploaded image (different schemas/prompts — technique is per-asset, Brand DNA is merged/aggregated per brand over time).
   - Matching embeddings: `gemini-embedding-2`, embed both `ReferenceAsset` structured metadata and the `BriefExtraction` requirement set into the same space (multimodal model also allows embedding the raw reference image directly, not just its extracted text — worth noting as an option to try if metadata-only matching underperforms).
   - Stage 7a (scene composition): `gemini-3-pro-image`, `contents=[brand_logo_ref, *matched_reference_images, prompt]` (≤14 images), prompt encodes BriefExtraction fields + Brand DNA constraints, asks for background/layout/copy but leaves the product slot as a marked placeholder.
   - Stage 7b (product placement): `gemini-3.6-flash` multimodal on the generated scene, `response_schema` returning an anchor bbox; then a plain Pillow compositing step pastes the real packshot; optional `gemini-3.1-flash-lite-image` touch-up pass for shadow/lighting blend only (never touches the pasted pixels' identity).
6. **Matching engine design** — pgvector cosine similarity over `gemini-embedding-2` vectors, scoped to `brand_id`, with hard filters (exact `format`/`channel` match boosts ranking); returns ranked `ReferenceAsset`s with which extracted element each contributed (layout from asset A, colour treatment from asset B, etc.) so Composition can cite its sources.
7. **Async orchestration** — each pipeline stage is its own API call keyed by `Brief.status` (simple state machine, MVP-friendly); slow stages (asset analysis, composition) run via FastAPI `BackgroundTasks` with the frontend polling `GET /api/briefs/{id}` for status, with a documented upgrade path to `arq`/Celery+Redis once retries/observability/scale matter.
8. **Backend setup with uv** — `uv init`, `uv add fastapi "uvicorn[standard]" google-genai pydantic-settings sqlmodel asyncpg pgvector pillow python-multipart`, `uv add --dev pytest httpx ruff`; layout: `app/backend/{main.py, api/, services/gemini_*.py, services/compositing.py, models/, core/config.py}`.
9. **FastAPI serving the frontend** (per the [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/frontend/#serve-a-frontend)) — API routers registered under `/api` first, `StaticFiles(directory="static", html=True)` mounted last at `/`, pointing at the Vite build output; dev-only CORS for the Vite dev server.
10. **Frontend setup** — `npm create vite@latest frontend -- --template react-ts`; Tailwind + shadcn/ui init; Google Fonts via self-hosted `@fontsource` packages wired into `tailwind.config` `fontFamily`; pages: Brief input/refine, Extraction review (resolve open questions), Reference library manager, Brand DNA viewer, Matching results, Composition/product-placement review, Final export.
11. **Dev workflow** — `uv run uvicorn app.backend.main:app --reload` + `npm run dev` with Vite `server.proxy` for `/api`.
12. **Production build & serve** — `npm run build` → copy `dist/` into backend `static/`; single process serves both.
13. **Docker** — multi-stage (`node` build stage for frontend, `python:slim`+`uv` runtime stage), Postgres/pgvector and object storage as separate services in compose.
14. **Testing & tooling** — `pytest` + `httpx.AsyncClient` for backend (mock `google-genai` client in tests), `ruff`; ESLint/Prettier for frontend.
15. **Checklist / next steps** — ordered TODO list for scaffolding `app/` from this doc, starting with the data model + stage 2/3 (refine/extract) as the first vertical slice.

## Verification

- Render `SETUP.md` and check it reads as one coherent runbook — no dangling references, every command copy-pasteable, every model ID matches what was verified above.
- Confirm every Gemini code snippet matches the real `google-genai` SDK surface (client instantiation, `generate_content`, `response_schema`, multi-image `contents`, `generate_images`) — no legacy API.
- Confirm the FastAPI serving section keeps `/api/*` routers mounted before the catch-all `StaticFiles(html=True)` mount so the SPA fallback doesn't shadow the API.
- Sanity-check the data model against all 8 pipeline stages — each stage should have a clear read/write entity and API endpoint in the doc.
