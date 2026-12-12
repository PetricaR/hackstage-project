# Redesign plan — One-Brief campaign studio

## What the app is today

A working 8-stage pipeline (brief → refine → extract → match → concept → copy deck → scene
render → packshot composite) with a functional but generic admin UI: white cards on
`slate-50`, a thin vertical stage rail, one long scrolling column, three top tabs.

Screenshot of the entry screen showed the core problem: the tool that produces campaign
artwork looks like a CRUD form, and 60% of the viewport is empty.

## Findings

### Visual
1. **No design system** — `slate-*` greys and raw `blue-600/700` mixed with the `brand-*`
   tokens that exist in `index.css`. Three different blues on one screen.
2. **Uniform card weight** — the finished artwork (the product of the whole app) gets the
   same white card, same width, same elevation as a text field.
3. **Dead viewport** — the entry screen ends a third of the way down the page.
4. **No dark surface** — every creative tool puts artwork on a dark canvas so colour reads
   true; here 2K campaign visuals sit in a 400px-wide light card.
5. **Display font barely used** — Archivo loaded, then used only at 16px.
6. **Aspect ratios broken** — history tiles are `aspect-video object-cover`, so 1:1 and 9:16
   campaign visuals get cropped through the headline.
7. **Native selects, inconsistent control heights** (h-9 / h-10 / py-1.5).
8. **Stage numbers as UI language** — "Stages 7 & 8" is internal pipeline jargon on the
   screen a marketer approves artwork on.
9. **Model IDs in the footer** — dev output in production chrome.

### Flow
10. **Five sequential manual clicks** (submit → refine → extract → match → generate), each
    with a wait and a scroll, before anything is rendered. No auto-advance.
11. **"Open in workspace" is a dead end** — `VisualHistory` calls
    `onSelectBrief={() => setTab('brief')}`, dropping the id; the workspace has no way to
    load an existing brief. A past campaign cannot be reopened.
12. **No routing** — no deep links, no back button, hard refresh loses the tab.
13. **Composition is a blind wait** — a 30–90s multi-model job (concept → copy deck →
    prompt → up to 3 scene renders with pre-flight → anchor → composite → QC) shows one
    spinner claiming "5–15 seconds".
14. **`POST /api/products/source` is unreachable from the UI** — the backend can find a
    packshot in Carrefour's promotions feed (and bring back the real prices with it), which
    is the app's best feature, and the frontend only offers manual upload.
15. **Two competing upload affordances** on the reference library ("Drag & Drop" toggle
    button *and* an "Upload" button).
16. **No toasts, no keyboard shortcuts, no escape-to-close, no scroll lock** on overlays.
17. `products` refetched keyed on `tab` — a workaround for missing shared state.

## Plan

### 1. Design system (`index.css`)
Semantic token layer over the Carrefour palette — `canvas`, `surface`, `surface-2`,
`line`, `fg`, `fg-muted`, `fg-subtle`, `brand-*`, `accent-*`, `ok/warn/bad` +
tints, `studio` (deep navy creative canvas). Tokens flip under `[data-theme="dark"]`, so
components carry no `dark:` variants. Elevation scale, motion keyframes (rise, shimmer,
sweep), `prefers-reduced-motion` respected, Archivo 800 for display moments.

### 2. App shell (`App.tsx` + `components/shell/`)
Fixed left rail (brand mark, nav, brand switcher, Gemini/model status, theme toggle) +
sticky contextual top bar. Hash router: `#/brief`, `#/brief/:id`, `#/campaigns`,
`#/brand` — deep links, back button, survives refresh, and makes "open in workspace" work.

### 3. Brief flow — three phases, one run button
- **Compose**: full-height composer, ⌘↵ to run, preset brief chips (social 1:1 /
  in-store 16:9 / story 9:16), inline guidance.
- **Run pipeline (default)**: one action chains refine → extract → match, stopping only if
  the extraction raises open questions. Step-by-step mode stays available behind a
  segmented control for demoing the individual stages.
- **Review**: structured brief as a spec sheet, open questions as a blocking "needs you"
  panel, matched references as a filmstrip with score bars + contribution chips.
- **Render**: artwork on a dark canvas at full width, scene↔final compare slider, packshot
  anchor overlay, side rail for concept / copy deck / pre-flight / prompt, export.

### 4. Real composition progress (backend + frontend)
Add `progress` (`{step, label, index, total}`) to `GeneratedVisual`, written at each step of
`pipeline.compose_visual` (including "render attempt 2 of 3"). Expose it plus the existing
`match_scores` on `GeneratedVisualRead`. Frontend renders a live step list with a
determinate bar instead of a lying spinner.

### 5. Campaigns gallery (was Visual History)
Format-aware tiles (no cropping), dark mounts, hover actions, status chips, search +
filter + counts, click-through to the workspace for that brief (rehydrated from
`GET /briefs/:id` + `/visual` + the reference list, using the now-exposed `match_scores`).

### 6. Brand studio (was Brand Settings)
Sectioned IA: Reference library (grid with per-asset analysis state and an inline detail
sheet), Brand DNA (parsed palette swatches, prominent lock state, logo preview), Packshots
(provenance badges + **"Find it for me"** wired to `/products/source`). Single dropzone.

### 7. UI kit
Button (sizes/tones/icon-only), Card (elevation), Select, SegmentedControl, Tabs, Toast
provider, Modal + Lightbox (escape, scroll lock, focus return), Skeleton, ProgressBar,
ScoreBar, StatTile, Kbd, Tooltip, EmptyState with action, PaletteStrip, AspectBox.

## Verification
`./start.sh test` (ruff, pytest, tsc, oxlint) plus headless-Chrome screenshots of all four
routes in light and dark.
