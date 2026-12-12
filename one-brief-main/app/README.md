# One-Brief

Turns a marketer's free-text brief into a finished Carrefour campaign visual, built from the
brand's own past creative and real product packshots.

FastAPI + uv on the backend, React (Vite + TypeScript + Tailwind) on the front, Google Gemini
for the AI stages. One process serves both the API and the SPA.

See [`../setup/SETUP.md`](../setup/SETUP.md) for the architecture rationale.

---

## Quick start

```bash
./start.sh            # dev: hot-reload backend on :8000 + Vite on :5173
./start.sh serve      # single process: builds the SPA, serves everything on :8000
./start.sh docker     # docker compose up --build
./start.sh test       # pytest, ruff, tsc, oxlint
./start.sh stop       # stop whatever it started
```

Flags: `--open`, `--clean` (wipe local DB + stored assets), `--port N`, `--frontend-port N`.

The script creates `backend/.env` from the example on first run, which starts in stub mode —
the whole pipeline works offline with no API key, which is what makes it demoable. Set
`GEMINI_API_KEY` and `USE_STUB_GEMINI=false` in `backend/.env` for real generation.

### Seed real Carrefour reference creative

```bash
cd backend && uv run python seed_carrefour.py
```

Loads two Carrefour Romania "Act for Good" ads as reference assets, with their structural
technique and the brand's DNA measured off the artwork (palette hexes sampled from pixels,
geometry as a share of frame). Re-runnable. Then pick **Carrefour Romania** in the brand
selector.

### Manual steps, if you'd rather not use the script

```bash
cd backend && cp .env.example .env && uv sync && uv run uvicorn main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

---

## The pipeline

| # | Stage | What it does | Model |
| --- | --- | --- | --- |
| 1 | Brief input | Marketer submits free text | — |
| 2 | Refinement | Improves clarity only — never scope or direction | `gemini-3.6-flash` |
| 3 | Structured extraction | Parses into a full brief; undetermined fields become questions, never guesses | `gemini-3.6-flash` |
| 4 | Reference library | Extracts the reusable structural technique from each uploaded past visual | `gemini-3.6-flash` |
| 5 | Brand DNA | Extracts brand constants from the same uploads | `gemini-3.6-flash` |
| 6 | Matching engine | Ranks references against the brief, assigns each structural element a source | `gemini-embedding-2` |
| 6b | Copy deck | Writes the exact on-visual strings, under the brief's own numbers | `gemini-3.6-flash` |
| 7 | Composition | Renders the layout around an empty product region | `models/gemini-3.1-flash-image` |
| 7c | Layout pre-flight | Checks copy fidelity and the empty region, and sends the layout back to be re-rendered | `gemini-3.6-flash` |
| 8 | Product imagery | Keys the packshot and composites it into the empty region | Pillow (no model) |
| 9 | Composite pre-flight | Checks the finished artwork for seams, duplicate products and grounding | `gemini-3.6-flash` |

Four design constraints run through this:

- **Stage 3 never invents.** A field it can't determine is left null and raised as an open
  question. The UI shows those as "not determined" in amber rather than filling the gap.
- **The image model never writes copy.** Stage 6b decides every string first — headline,
  descriptor, both prices, validity dates, the OUG 34/2022 price-history disclosure, unit
  price — and stage 7 is handed those strings to typeset. Asked to write its own, an image
  model produces Romanian that looks right and reads wrong: dropped diacritics, invented
  prices, a legal line whose figure came from nowhere. The deck is a JSON field on the
  visual, so the numbers are reviewable against the brief without reading them back off
  the artwork. Fields the brief doesn't supply stay null rather than being filled in.
- **Stage 8 never regenerates the product.** The empty region is decided in
  `services/layout.py`, stated to the image model, and handed to the compositor; a vision
  call still locates the region and is used when it agrees. Pillow then pastes the actual
  packshot pixels. The product in the output is the product as photographed, which is what
  makes the result usable for a real campaign. The optional lighting touch-up
  (`ENABLE_IMAGE_TOUCHUP`) re-renders the frame and therefore gives that guarantee up — it is
  off by default.
- **Brand DNA can be locked.** Extraction is a starting point, not an authority: a wrong
  palette or logo rule is reproduced into every visual the brand ever generates. `PUT
  /api/brands/{id}/dna` sets values by hand, and `locked: true` stops background
  re-extraction from overwriting reviewed ones.

Stages 4/5 and 7/8 are pairs over the same input: 4 extracts what may vary while 5 extracts
what must stay fixed; 7 builds the layout and 8 drops the real product into it.

### Packshots are keyed before they are composited

`services/cutout.py` removes a packshot's own background on upload. This is not a nicety:
paste a photo crop straight into the layout and the output carries a rectangle of the
backdrop it was shot against, sitting on the brand gradient — the single most obvious tell
that a visual was assembled rather than shot, and one no amount of prompting downstream can
repair.

The background is found by flooding inward from the frame edges, comparing each pixel to
the neighbour it was reached from, so a smooth studio gradient is followed all the way in
while a product edge stops it. There is no tolerance that works for photographs in general
— it depends on the grain in the file and the contrast the product happens to have against
its backdrop — so the key runs at every tolerance on a ladder and keeps the one whose
silhouette is smoothest. A flood still stalled in a noisy background leaves a ragged fringe;
one that has broken through the product leaves a lace of holes. Both have far more edge per
unit of area than a product outline does, which is what `_complexity` measures.

Afterwards the matte is pulled just inside the subject, the old backdrop's colour is taken
out of the soft edge (otherwise it survives as a coloured rim), fragments too small to be
part of the product are dropped, and the result is trimmed. The contact shadow in stage 8 is
built from the product's own silhouette rather than an ellipse.

What keying cannot fix, it reports. `cutout.inspect` records a note on the product when the
packshot runs off its own frame — it will composite as though cut off by a straight line —
or is too small to hold up against 2K type. Both are invisible in a thumbnail and obvious
in the finished artwork, so the note is shown next to the packshot in the picker.

### When there is no packshot, the app goes and finds one

A brief naming a product nobody has uploaded used to stop at stage 8 with the product region
left empty. `services/packshot_sourcing.py` now works down a cascade, and stops at the first
rung that answers:

| # | Source | What you get | Review needed |
| --- | --- | --- | --- |
| 1 | **Carrefour weekly promotions feed** (`CARREFOUR_PROMOTIONS_URL`) | The retailer's own published packshot for the product in the promotion, already on white — plus its real prices, discount and validity dates | No |
| 2 | **The open web**, via a search-grounded model call | A real photograph, provenance and usage rights unverified | Yes — rights |
| 3 | **Generated** (`ENABLE_PACKSHOT_GENERATION`) | A model's depiction of the product. Not a photograph of anything | Yes — must be replaced |

`POST /api/products/source` runs it on demand; `pipeline.compose_visual` runs it
automatically when the brief names a product with no packshot on file, and registers what it
finds against the brand so the next brief resolves straight away.

**The three are not interchangeable, and the code never treats them as such.** Every result
carries `is_photograph` and a `note`; the provenance is written onto the `Product` row rather
than discarded once the bytes are stored; a non-photographic packshot pushes its warning onto
the generated visual itself; and the picker labels a generated one in red, as
`— GENERATED`, because that picker is the last screen before someone approves artwork that
tells a shopper what they are buying. Rung 3 exists so the pipeline can finish, not so a
price advertisement can carry a picture of something nobody photographed. Set
`ENABLE_PACKSHOT_GENERATION=false` where that trade is not acceptable at all.

Feed matching is diacritic-insensitive and scored on how much of the brief's product name a
row covers, with a floor (`MIN_NAME_SCORE`). Grocery feeds are dense with near-misses —
"Ceafă de porc dezosată marinată" scores 0.45 against a brief for "Ceafă de porc iberic fără
os feliată Wau", which scores 1.00 — and a confidently wrong packshot is worse than none,
because it composites at full photographic fidelity into artwork that otherwise looks
finished.

### Why the technique fields are so granular

Retail promo creative is built from specific devices, and collapsing them into "layout" and
"typography" loses exactly what the composition stage needs to rebuild. The Carrefour
references carry a dual price lockup (full price above members' price, rule-separated), a
loyalty badge, a validity date range, an origin/quality line, a rotated multi-size headline
and a persistent app footer — so each of those is its own field on both the technique and DNA
schemas, and each is prompted for by name. Correct one with `PATCH
/api/brands/{id}/references/{ref_id}`; it re-embeds, so matching ranks on the correction.

---

## Layout

```text
app/
  start.sh                   dev / serve / docker / test / stop
  backend/
    main.py                  API routers first, SPA catch-all mounted last
    seed_carrefour.py        loads the real Carrefour references + measured Brand DNA
    seed_assets/             the two source creatives
    core/                    config, db, blob storage
    models/core.py           SQLModel tables
    schemas/                 ai.py (Gemini response_schema), api.py (HTTP bodies)
    services/
      gemini_text.py         stages 2, 3, 6b
      gemini_vision.py       stages 4, 5, 7b, 7c, 9
      gemini_embed.py        stage 6 embeddings
      gemini_image.py        stage 7a (Interactions API)
      layout.py              where the product goes, shared by stages 7 and 8
      cutout.py              packshot keying, despeckling and contact shadows
      packshot_sourcing.py   promotions feed -> web -> generated, with provenance
      compositing.py         stage 8 (Pillow)
      matching.py            stage 6 ranking + element assignment
      pipeline.py            background orchestration
      prompts.py             every model-facing prompt
      stub.py                deterministic offline stand-ins
    tests/
  frontend/
    src/lib/api.ts           typed client
    src/lib/router.ts        hash routes: #/brief, #/brief/:id, #/campaigns, #/brand
    src/lib/theme.ts         light/dark, written as data-theme on <html>
    src/pages/               BriefWorkspace (1,2,3,6,7,8), BrandStudio (4,5,8), Campaigns
    src/components/ui/       shadcn-style primitives on semantic tokens
    src/components/          CampaignCanvas (artwork review), PipelineProgress (the rail)
```

## Tests and lint

```bash
cd backend
uv run pytest                # 41 tests, all run against the stub — no API calls
uv run ruff check .

cd ../frontend
npm run build                # tsc -b typechecks
npm run lint
```

---

## Notes on choices

**SQLite by default, Postgres when you need it.** `DATABASE_URL` takes either. Embeddings live
in a JSON column and stage 6 brute-forces cosine similarity in Python — for a per-brand library
of tens to low hundreds of assets that's sub-millisecond, and it means the app runs with no
external services. `services/matching.py` documents the pgvector swap; `rank_references` has the
signature to make it a drop-in change.

**Background tasks, not a queue.** Stages 4, 5, 7 and 8 run via FastAPI `BackgroundTasks` and the
frontend polls. That's deliberate for an MVP — the state machine lives on `Brief.status`, so
moving to `arq` or Celery later doesn't change the API shape. Worth doing once you need retries
or observability.

**Model IDs are settings, not constants.** They were verified against Google's live docs on
2026-07-26; Gemini ships fast. Bump the env vars, no code change. There is one image model for
the whole app — the layout render, the optional touch-up and the packshot stand-in all draw on
`GEMINI_IMAGE_MODEL`, because a second image model is a second answer to "what drew this?"
