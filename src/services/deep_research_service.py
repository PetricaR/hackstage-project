"""
Deep Research Campaign Intelligence Service
=============================================
Two-stage pipeline extracted from tests/api/test_deep_research.py:

  Stage 1 — Gemini 3.1 Pro + Google Search (~10-20s)
            Strategic planner with live market intelligence.
            Returns a precision JSON brief for Stage 2.

  Stage 2 — Deep Research Agent (~5-15 min)
            Autonomous product intelligence: plan → search → read → synthesise.
            Streams progress events; returns a cited markdown report.
"""
import json
import logging
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed as _as_completed
from typing import Dict, Iterator, List, Optional

logger = logging.getLogger(__name__)

PLANNER_MODEL = "gemini-3.1-pro-preview"
DEEP_RESEARCH_AGENT = "deep-research-pro-preview-12-2025"

_PLANNER_SYSTEM = """\
You are a world-class retail merchandising strategist specialising in Romanian \
grocery e-commerce. You combine deep category knowledge with real-time market \
intelligence gathered via Google Search. Your outputs are actionable, specific, \
and grounded in verified market data — never generic or speculative.\
"""


# ── Client ──────────────────────────────────────────────────────────────────


def make_client():
    """
    Create a Google GenAI client using GOOGLE_API_KEY.
    Falls back to GCP Secret Manager if the env var is absent.
    Vertex AI is NOT used — the Interactions API returns 403 on Vertex.
    """
    from google import genai

    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        try:
            from config.secrets import get_gemini_api_key
            api_key = get_gemini_api_key()
        except Exception as e:
            logger.warning(f"config.secrets unavailable: {e}")
    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY not found. "
            "Set the environment variable or ensure GCP Secret Manager "
            "secret 'gemini-api-key' is accessible."
        )
    return genai.Client(api_key=api_key)


# ── Stage 1 helpers ──────────────────────────────────────────────────────────


def _build_planner_prompt(brief: Dict) -> str:
    name       = brief.get("campaign_name", "")
    theme      = brief.get("campaign_theme", "")
    emotion    = brief.get("target_emotion", "")
    budget_min = brief.get("budget_min", 0)
    budget_max = brief.get("budget_max", 500)
    categories = brief.get("categories", [])
    market     = brief.get("market", "Romania")
    language   = brief.get("language", "ro")

    return f"""\
## Task
You are briefing a Deep Research AI agent that will spend the next 10-15 minutes \
autonomously searching the web to discover the best products for this campaign. \
Your brief must be laser-focused — every word shapes what the agent searches for.

## Campaign Input
- **Name:** {name}
- **Theme:** {theme}
- **Target emotion:** {emotion}
- **Budget per product:** {budget_min}–{budget_max} RON
- **Focus categories:** {', '.join(categories)}
- **Market:** {market}, {language.upper()} language output

## Your Instructions (execute in order)

### Step 1 — Market Reconnaissance (use Google Search)
Search for current information about:
1. What products are trending in Romanian retail for {name.split()[0] if name else 'this occasion'} 2026
2. What Bringo, Kaufland, Carrefour, Lidl, Mega Image are currently promoting
3. Consumer sentiment and gift-giving trends for this occasion in Romania
4. Price anchors: what do premium vs budget shoppers typically spend

### Step 2 — Category Intelligence
Based on your research, identify:
- Which specific sub-categories have the highest purchase intent for this campaign
- Which categories are oversaturated (avoid these in the brief)
- Which premium niches have strong margins and gift potential
- Seasonal availability constraints

### Step 3 — Produce the Research Brief
Write a JSON object that the Deep Research agent will use as its mission brief.
The JSON must be precise, actionable, and informed by your Step 1-2 findings.

```json
{{
  "campaign_headline": "compelling Romanian headline for {name}",
  "campaign_tagline": "short punchy tagline (max 8 words)",
  "campaign_summary": "3-4 sentence summary in Romanian explaining the campaign's emotional story and commercial opportunity",
  "target_segments": [
    {{"segment": "name", "description": "who they are", "spend_profile": "budget/mid/premium", "key_products": ["type1", "type2"]}}
  ],
  "market_context": "2-3 sentences on current market trends your Google Search found — cite specific facts",
  "competitor_intelligence": "what Kaufland/Carrefour/Lidl are promoting right now for this occasion",
  "priority_product_types": [
    {{
      "product_type": "specific product type (e.g. 'ciocolata belgiana cutie cadou')",
      "why": "1 sentence why this is a priority based on market research",
      "price_anchor": "typical price in RON",
      "search_queries": ["exact Romanian query 1", "exact Romanian query 2"]
    }}
  ],
  "avoid_categories": ["category to avoid and why"],
  "deep_research_mission": "A single paragraph written directly to the Deep Research agent, telling it exactly what to search for, what sources to prioritise (specific retailer sites), what to avoid, and what the final product table must contain. Be specific — name sites, product types, price ranges.",
  "pricing_strategy": "how to balance hero/supporting/budget tiers for this campaign",
  "success_criteria": "what a perfect product selection for this campaign looks like"
}}
```

Output ONLY the JSON object for the actual campaign. No preamble, no explanation.\
"""


def run_planner(brief: Dict, client) -> Dict:
    """
    Stage 1: Gemini 3.1 Pro + Google Search grounding.
    Researches live market conditions and produces a Deep Research mission brief.
    Returns the parsed JSON plan dict.
    """
    from google.genai import types as genai_types

    logger.info(f"[Stage 1] Running {PLANNER_MODEL} + Google Search…")
    t0 = time.time()

    response = client.models.generate_content(
        model=PLANNER_MODEL,
        contents=_build_planner_prompt(brief),
        config=genai_types.GenerateContentConfig(
            system_instruction=_PLANNER_SYSTEM,
            tools=[
                genai_types.Tool(google_search=genai_types.GoogleSearch()),
                genai_types.Tool(url_context=genai_types.UrlContext()),
            ],
            temperature=1.0,
            thinking_config=genai_types.ThinkingConfig(thinking_level="high"),
        ),
    )

    raw_text = response.text
    elapsed = time.time() - t0
    logger.info(f"[Stage 1] Done in {elapsed:.1f}s")

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.MULTILINE).strip()
    try:
        plan = json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if m:
            plan = json.loads(m.group(0))
        else:
            logger.error("[Stage 1] Could not parse JSON from planner response")
            plan = {"raw_response": raw_text}

    logger.info(f"[Stage 1] Headline: \"{plan.get('campaign_headline', '')}\"")
    logger.info(f"[Stage 1] Priority types: {len(plan.get('priority_product_types', []))}")
    return plan


# ── Stage 2 helpers ──────────────────────────────────────────────────────────


def _build_deep_research_prompt(brief: Dict, plan: Dict) -> str:
    name            = brief.get("campaign_name", "")
    theme           = brief.get("campaign_theme", "")
    emotion         = brief.get("target_emotion", "")
    budget_min      = brief.get("budget_min", 0)
    budget_max      = brief.get("budget_max", 500)
    market          = brief.get("market", "Romania")
    target_products = brief.get("target_products", 30)

    mission    = plan.get("deep_research_mission", "")
    market_ctx = plan.get("market_context", "")
    competitor = plan.get("competitor_intelligence", "")
    success    = plan.get("success_criteria", "")
    priority   = plan.get("priority_product_types", [])
    avoid      = plan.get("avoid_categories", [])
    pricing    = plan.get("pricing_strategy", "")

    priority_block = "\n".join(
        f"  {i+1}. **{pt.get('product_type', '')}** — {pt.get('why', '')}\n"
        f"     Price anchor: {pt.get('price_anchor', 'N/A')} RON\n"
        f"     Search with: {', '.join(pt.get('search_queries', []))}"
        for i, pt in enumerate(priority)
    )
    avoid_block = "\n".join(f"  - {a}" for a in avoid) if avoid else "  - None specified"

    return f"""\
# Deep Research Mission: {name}

## Context
You are a senior product intelligence analyst for Bringo, a Romanian grocery \
delivery platform. You have been briefed by a strategic planner who has already \
researched market trends. Your job is to execute exhaustive web research to \
discover, verify, and curate the definitive product list for this campaign.

## Campaign Brief
- **Campaign:** {name}
- **Theme:** {theme}
- **Target emotion:** {emotion}
- **Budget range:** {budget_min}–{budget_max} RON per product
- **Market:** {market}
- **Pricing strategy:** {pricing}

## Market Intelligence (from strategic planner)
{market_ctx}

**Competitor activity:**
{competitor}

## Your Research Mission
{mission}

## Priority Product Types to Research
{priority_block}

## Categories to Avoid
{avoid_block}

## Success Criteria
{success}

---

## Research Objectives

1. **MANDATORY:** Discover EXACTLY {target_products} specific, currently-available products in Romanian \
retail (bringo.ro, kaufland.ro, carrefour.ro, lidl.ro, mega-image.ro, emag.ro, altex.ro). \
Do NOT stop before you have {target_products} rows in the product table. If you run out of \
products in one category, expand to adjacent categories that fit the campaign theme. \
Search multiple retailer sites. Search in multiple languages (Romanian and English). \
Keep searching until you have {target_products} verified products.

2. Verify each product: confirm it is in stock, priced within \
{budget_min}–{budget_max} RON, and genuinely fits the \
"{emotion}" emotion of {name}. If price is unknown, include the product and note "verificați prețul".

3. Curate the final selection: assign each product a role (hero / supporting / budget_pick) \
and a Campaign Fit Score using the rubric below.

**Campaign Fit Score rubric:**
- **9-10** — Defines the campaign. Iconic, emotionally resonant, widely available, excellent gift potential
- **7-8** — Strongly relevant, good value, clearly fits the brief
- **5-6** — Fits the theme but limited differentiation or availability
- **Below 5** — Exclude from final table

## Required Output Format

### Section 1: Executive Summary
3-4 sentences on what you found, key market insights, and your selection rationale.

### Section 2: Product JSON Array

Output ALL selected products as a JSON array inside a fenced code block:

```json
[
  {{
    "product_name": "exact product name as listed on the retailer site",
    "brand": "brand/producer name",
    "category": "product category (e.g. Vin, Ciocolată, Parfum, Cosmetice)",
    "price_ron": "price as string e.g. '49.99'",
    "discount": "discount string e.g. '-20%' or '' if none",
    "role": "hero | supporting | budget_pick",
    "fit_score": "score 1-10",
    "description": "2-3 sentence product description including key specs, flavour, size, or features",
    "image_url": "direct URL to the product image (jpg/png/webp) — find the actual image src from the product page",
    "source_url": "full URL to the product page",
    "retailer": "retailer name e.g. Kaufland, Carrefour, Mega Image, Bringo"
  }}
]
```

**IMPORTANT rules:**
- `image_url`: navigate to each product page and extract the actual image URL (direct link to .jpg/.png/.webp). Do not leave blank.
- `description`: include enough detail (size, variant, key ingredients/specs) for accurate catalog matching.
- Roles: **hero** (3-5 products), **supporting** (as many as needed), **budget_pick** (5-10 products)
- **REQUIRED: Exactly {target_products} products. This is a hard requirement. Do not stop until you have {target_products} objects.**

### Section 3: Bundle Recommendations
Suggest 2-3 product bundles with names, constituent products, and estimated combined price.

### Section 4: Research Notes
List the specific URLs you found most valuable, and note any surprising findings.\
"""


def stream_deep_research_events(brief: Dict, plan: Dict, client) -> Iterator[Dict]:
    """
    Stage 2: Deep Research Agent — autonomous product intelligence.
    Yields SSE-compatible event dicts:
      {"type": "start",    "interaction_id": "..."}
      {"type": "thought",  "text": "..."}
      {"type": "delta",    "text": "..."}
      {"type": "complete", "elapsed": 12.3, "chars": 4567}
      {"type": "error",    "message": "..."}

    Handles network reconnections automatically (research takes 5-15 min).
    """
    prompt = _build_deep_research_prompt(brief, plan)
    logger.info(f"[Stage 2] Launching {DEEP_RESEARCH_AGENT}…")
    t0 = time.time()

    interaction_id: Optional[str] = None
    last_event_id:  Optional[str] = None
    final_text      = ""
    is_complete     = False

    def _process_stream(event_stream):
        nonlocal interaction_id, last_event_id, final_text, is_complete
        for chunk in event_stream:
            if chunk.event_type == "interaction.start":
                interaction_id = chunk.interaction.id
                logger.info(f"[Stage 2] Interaction: {interaction_id}")
                yield {"type": "start", "interaction_id": interaction_id}

            if chunk.event_id:
                last_event_id = chunk.event_id

            if chunk.event_type == "content.delta":
                if chunk.delta.type == "text":
                    final_text += chunk.delta.text
                    yield {"type": "delta", "text": chunk.delta.text}
                elif chunk.delta.type == "thought_summary":
                    thought = chunk.delta.content.text[:160].replace("\n", " ")
                    logger.info(f"[Stage 2] ◦ {thought}…")
                    yield {"type": "thought", "text": thought}

            if chunk.event_type == "interaction.complete":
                elapsed = round(time.time() - t0, 1)
                logger.info(f"[Stage 2] Complete — {elapsed}s, {len(final_text):,} chars")
                is_complete = True
                yield {"type": "complete", "elapsed": elapsed, "chars": len(final_text)}
            elif chunk.event_type == "error":
                msg = str(getattr(chunk, "error", chunk))
                logger.error(f"[Stage 2] Error: {msg}")
                is_complete = True
                yield {"type": "error", "message": msg}

    try:
        initial_stream = client.interactions.create(
            input=prompt,
            agent=DEEP_RESEARCH_AGENT,
            background=True,
            store=True,
            stream=True,
            agent_config={
                "type": "deep-research",
                "thinking_summaries": "auto",
            },
        )
        yield from _process_stream(initial_stream)
    except Exception as e:
        logger.warning(f"[Stage 2] Initial stream dropped: {e}")

    # Reconnect loop — research takes 5-15 min, network drops are common
    while not is_complete and interaction_id:
        logger.info(f"[Stage 2] Reconnecting (last event: {last_event_id})…")
        time.sleep(5)
        try:
            yield from _process_stream(
                client.interactions.get(
                    id=interaction_id,
                    stream=True,
                    last_event_id=last_event_id,
                )
            )
        except Exception as e:
            logger.warning(f"[Stage 2] Reconnect failed: {e}")

    # Yield the full raw report as a final event so the caller can parse products
    yield {"type": "raw_report", "text": final_text}


# ── Stage 3: Catalog matching ────────────────────────────────────────────────


def match_to_catalog(dr_products: List[Dict], brief: Dict) -> List[Dict]:
    """
    Stage 3: Map each Deep Research product to the best Bringo catalog product.
    1. Parallel vector searches (top-10 candidates per DR product)
    2. Rerank candidates per DR product using Vertex AI Ranking API
    3. Collect unique catalog products (preserve DR order/roles)
    4. Batch BQ fetch for image_url, original_price, producer
    Returns catalog-enriched products with DR roles/scores preserved.
    """
    try:
        from api.dependencies import get_search_engine, get_reranker
        engine = get_search_engine()
        reranker = get_reranker()
    except Exception as e:
        logger.error(f"[Stage 3] SearchEngine/Reranker unavailable: {e}")
        return []

    # ── Step 1: Parallel vector searches (top-10 candidates per DR product) ──
    def _search_and_rerank(args):
        idx, dr = args
        # Include description for richer semantic matching
        query = ' '.join(filter(None, [
            dr.get('product_name', ''),
            dr.get('brand', ''),
            dr.get('category', ''),
            dr.get('description', ''),
        ])).strip()
        if not query:
            return idx, [], dr
        try:
            candidates = engine.search_by_text(query, num_neighbors=10, filter_in_stock=False)
            if not candidates:
                return idx, [], dr
            # Ensure candidates have 'id' field required by reranker
            for c in candidates:
                if 'id' not in c:
                    c['id'] = str(c.get('product_id', ''))
            ranked = reranker.rerank(query=query, candidates=candidates, top_n=len(candidates))
            return idx, ranked, dr
        except Exception as exc:
            logger.warning(f"[Stage 3] Search/rerank failed for '{query}': {exc}")
            return idx, [], dr

    ordered = [None] * len(dr_products)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(_search_and_rerank, (i, dr)): i for i, dr in enumerate(dr_products)}
        for future in _as_completed(futures):
            idx, results, dr = future.result()
            ordered[idx] = (results, dr)

    # ── Step 2: Collect unique catalog products (preserve DR order) ─────
    seen_ids: set = set()
    raw_matches: List[tuple] = []  # (pid, catalog_result, dr_product)
    for results, dr in ordered:
        if not results:
            continue
        for r in results:
            pid = str(r.get('product_id') or r.get('id', ''))
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                raw_matches.append((pid, r, dr))
                break  # top-ranked match per DR product

    if not raw_matches:
        logger.warning("[Stage 3] No catalog matches found — returning empty list (final list must be from Bringo catalog)")
        return []

    # ── Step 3: Batch BQ enrichment for image_url / producer / discount ──
    all_pids = [pid for pid, _, _ in raw_matches]
    bq_data: Dict[str, Dict] = {}
    try:
        from google.cloud import bigquery as _bq
        from config.settings import settings as _s
        _bq_client = _bq.Client(project=_s.PROJECT_ID)
        ids_str = ', '.join(f"'{pid}'" for pid in all_pids)
        bq_query = f"""
            SELECT id, image_url, original_price, discount_percentage, producer, url
            FROM `{_s.PROJECT_ID}.{_s.BQ_DATASET}.{_s.BQ_TABLE}`
            WHERE id IN ({ids_str})
        """
        bq_rows = list(_bq_client.query(bq_query).result())
        bq_data = {str(row.id): dict(row) for row in bq_rows}
        logger.info(f"[Stage 3] BQ enriched {len(bq_data)}/{len(all_pids)} products")
    except Exception as e:
        logger.warning(f"[Stage 3] BQ enrichment skipped: {e}")

    # ── Step 4: Assemble final enriched list ─────────────────────────────
    enriched: List[Dict] = []
    for pid, r, dr in raw_matches:
        bq = bq_data.get(pid, {})
        price_raw = float(r.get('price') or 0.0)
        original_price = float(bq.get('original_price') or price_raw)
        discount_pct = float(bq.get('discount_percentage') or 0)
        discount_str = f"-{discount_pct:.0f}%" if discount_pct > 0 else ''
        if not discount_str and original_price > price_raw > 0:
            discount_str = f"-{((original_price - price_raw) / original_price * 100):.0f}%"

        enriched.append({
            # ── Bringo catalog product (matched via vector search + reranking) ──
            'product_id':      pid,
            'product_name':    r.get('product_name') or dr.get('product_name', ''),
            'brand':           bq.get('producer') or r.get('producer') or dr.get('brand', ''),
            'category':        r.get('category') or dr.get('category', ''),
            'price_ron':       f"{price_raw:.2f}" if price_raw else dr.get('price_ron', ''),
            'in_stock':        r.get('in_stock', True),
            'image_url':       bq.get('image_url') or dr.get('image_url', ''),
            'product_url':     bq.get('url') or r.get('product_url', ''),
            # ── Deep Research metadata (market product that triggered the match) ──
            'role':            dr.get('role', 'supporting'),
            'fit_score':       dr.get('fit_score', '7'),
            'discount':        discount_str,
            'dr_product_name': dr.get('product_name', ''),
            'dr_description':  dr.get('description', ''),
            'dr_image_url':    dr.get('image_url', ''),
            'dr_source_url':   dr.get('source_url', ''),
            'dr_retailer':     dr.get('retailer', ''),
            # ── Catalog match quality ──
            'ranking_score':   r.get('ranking_score'),
            'similarity_score': r.get('similarity_score'),
        })

    logger.info(f"[Stage 3] Catalog matching complete: {len(enriched)} products")
    return enriched


# ── Product parser ────────────────────────────────────────────────────────────


def parse_products(text: str) -> List[Dict]:
    """
    Extract the product table from the Deep Research markdown report.
    Tries: fenced JSON → bare JSON array → 9-col markdown table → bullet list.
    """
    if not text:
        return []

    # 1. Fenced JSON block
    m = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if m:
        try:
            products = json.loads(m.group(1))
            if isinstance(products, list) and products and isinstance(products[0], dict):
                logger.info(f"Parsed {len(products)} products from fenced JSON")
                return products
        except json.JSONDecodeError:
            pass

    # 2. Bare JSON array
    for m in re.finditer(r"\[(\s*\{.*?\}\s*,?\s*)+\]", text, re.DOTALL):
        try:
            products = json.loads(m.group(0))
            if isinstance(products, list) and products and isinstance(products[0], dict):
                logger.info(f"Parsed {len(products)} products from JSON array")
                return products
        except json.JSONDecodeError:
            continue

    # 3. Markdown table — handle variable column counts (9-col legacy or 10-col with Product Code)
    products = []
    for row in re.findall(r"^\|(.+)\|$", text, re.MULTILINE):
        cols = [c.strip() for c in row.split("|")]
        cols = [c for c in cols if c]
        if not cols:
            continue
        if all(re.match(r"^[-:\s]+$", c) for c in cols):  # separator row
            continue
        low = cols[0].lower()
        if low in ("#", "no", "nr", "product name", "product code", "produs", "product", "name", "nume", "cod"):
            continue
        # Skip row number column
        offset = 1 if re.match(r"^\d+$", cols[0]) else 0
        c = cols[offset:]
        # Detect if second column is product code (10-col) or product name (9-col)
        # 10-col: Product Code | Product Name | Brand | Category | Price | Discount | Role | Score | URL
        # 9-col:  Product Name | Brand | Category | Price | Discount | Role | Score | URL
        has_product_code = len(c) >= 9  # 10-col table has at least 9 remaining cols after row number
        if has_product_code:
            products.append({
                "product_code": c[0] if len(c) > 0 else "",
                "product_name": c[1] if len(c) > 1 else "",
                "brand":        c[2] if len(c) > 2 else "",
                "category":     c[3] if len(c) > 3 else "",
                "price_ron":    c[4] if len(c) > 4 else "",
                "discount":     c[5] if len(c) > 5 else "",
                "role":         c[6] if len(c) > 6 else "",
                "fit_score":    c[7] if len(c) > 7 else "",
                "source_url":   c[8] if len(c) > 8 else "",
            })
        else:
            products.append({
                "product_code": "",
                "product_name": c[0] if len(c) > 0 else "",
                "brand":        c[1] if len(c) > 1 else "",
                "category":     c[2] if len(c) > 2 else "",
                "price_ron":    c[3] if len(c) > 3 else "",
                "discount":     c[4] if len(c) > 4 else "",
                "role":         c[5] if len(c) > 5 else "",
                "fit_score":    c[6] if len(c) > 6 else "",
                "source_url":   c[7] if len(c) > 7 else "",
            })

    if products:
        logger.info(f"Extracted {len(products)} products from markdown table")
        return products

    # 4. Bullet / numbered list fallback
    items = re.findall(
        r"^(?:\d+\.|[-*•])\s+\*{0,2}(.+?)\*{0,2}(?:\s*[-–—].*)?$",
        text, re.MULTILINE,
    )
    products = [
        {"product_code": "", "product_name": i.strip(), "brand": "", "category": "", "price_ron": "",
         "discount": "", "role": "", "fit_score": "", "source_url": ""}
        for i in items if i.strip()
    ]
    if products:
        logger.info(f"Extracted {len(products)} items from list")
    return products
