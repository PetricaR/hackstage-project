# End-to-End Pipeline Audit & Bug Fixing Plan

Goal: Audit the entire campaign creation and visual generation pipeline end-to-end to eliminate contradictions, fix bugs, ensure correct data/parameter connections across all pipeline stages, and verify clear, accurate error reporting.

---

## User Review Required

> [!IMPORTANT]
> This is a comprehensive audit under `/goal`. All pipeline stages (Packshot Sourcing -> Copy Deck -> Scene Rendering -> Anchor Detection -> Compositing -> Pre-flight Check -> Offer Block Typesetting) will be audited for correct parameter propagation, error messaging, and edge cases.

---

## Proposed Audit & Refinement Areas

### 1. Model Configuration & Model Consistency
- Audit `gemini_client.py`, `gemini_text.py`, `gemini_image.py`, and `gemini_vision.py`.
- Ensure model names align with project requirements (`gemini-3.6-flash` / `imagen-3.0-generate-002` or configured Gemini model constants) and fallback paths are clean without misleading error messages.

### 2. Prompting & Category Staging Consistency
- Audit `app/backend/services/prompts.py`:
  - Check `build_composition_prompt`, `build_no_packshot_prompt`, `build_copy_deck_prompt`, `build_concept_prompt`.
  - Ensure category context (`CATEGORY_CONTEXT_LIBRARY`) is consistently applied in all prompt builders so props, surfaces, and emblems match product categories.
  - Eliminate any remaining hardcoded instructions that contradict category-specific staging.

### 3. Pipeline Orchestration & Connection Logic
- Audit `app/backend/services/pipeline.py`:
  - Trace `compose_visual`, `compose_no_packshot_visual`, `_recut_and_recomposite`, and progress callback reporting.
  - Verify parameter passing between steps (e.g. `category_context`, `copy_deck`, `offer_slot`, `slot_anchor`, `preflight` results).
  - Verify error messages when a step fails (e.g., Gemini API errors, cutout failure, slot detection failure) to ensure user receives actionable, non-misleading diagnostics.

### 4. Packshot Sourcing, Cutout, and Compositing Engine
- Audit `packshot_sourcing.py`, `cutout.py`, and `compositing.py`:
  - Check image format conversions, alpha channel preservation, and edge decontamination.
  - Verify anchor box bounds logic across different aspect ratios (`1:1`, `9:16`, `16:9`).

### 5. Layout & Offer Block Overlay
- Audit `offer_block.py`, `layout.py`, and `formats.py`:
  - Verify price lockups, badge placements, diacritics, and reserved clear space calculations across formats.

### 6. Frontend UI State & Progress Sync
- Audit `BriefWorkspace.tsx` and frontend API interfaces:
  - Verify step progress visualization for steps 1 through 6.
  - Ensure toggle state transitions (Pure AI Hero Staging vs Packshot Staging) update prompt structures correctly.

---

## Verification Plan

### Automated Tests
- Run `pytest` across all backend service tests (`app/backend/tests/`).
- Verify edge cases with unit tests for cutout, prompts, pipeline, offer_block, and formats.

### Frontend Validation
- Run `npm --prefix app/frontend run build` to ensure type safety and error-free builds.
