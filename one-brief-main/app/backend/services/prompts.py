"""All model-facing prompts, in one place so they can be reviewed and tuned as a set.

The extraction prompts name the anatomy of retail promotional creative explicitly — dual
pricing, loyalty badges, validity dates, origin/quality lines. Asking for "layout and
colours" produces vague answers on this material; asking for the specific devices retail
promo work is actually built from produces reusable ones.
"""

import re

CATEGORY_CONTEXT_LIBRARY: dict[str, dict[str, str | list[str]]] = {
    "beef": {
        "label": "Beef & Steak",
        "keywords": ["vita", "vită", "beef", "steak", "antricot", "vrăbioară", "vrabioara", "muschi vita", "mușchi vită", "tomahawk", "toma-hawk", "burger vita"],
        "surface": "rustic dark wooden cutting board or dark slate slab",
        "props": "fresh rosemary sprigs, coarse sea salt flakes, whole black peppercorns, chef's knife, garlic cloves",
        "staging": "juicy sliced grilled beef steak served on a rustic dark wooden cutting board or dark slate slab, garnished with fresh rosemary sprigs, coarse sea salt flakes, cracked black peppercorns, and a stainless steel chef's knife",
        "emblem": "a fine gold line-art beef cut diagram mark",
    },
    "pork": {
        "label": "Pork",
        "keywords": ["porc", "pork", "ceafa", "ceafă", "cotlet", "pulpă porc", "pulpa porc", "cărnați", "carnați", "carnati", "jambon porc", "costiță", "costita"],
        "surface": "seasoned cast-iron pan or dark textured rustic slate slab",
        "props": "thyme sprigs, roasted garlic cloves, cracked black pepper, sea salt flakes",
        "staging": "juicy fan-sliced grilled pork steak served on a dark textured rustic slate slab or seasoned cast-iron pan with fresh thyme sprigs, roasted garlic bulb, sea salt flakes, and black peppercorns",
        "emblem": "a fine gold line-art pork cut diagram mark",
    },
    "poultry": {
        "label": "Chicken & Poultry",
        "keywords": ["pui", "chicken", "curcan", "turkey", "rață", "rata", "piept pui", "pulpe pui", "aripi pui", "poultry"],
        "surface": "clean light wooden cutting board or marble prep block",
        "props": "fresh lemon halves, parsley sprigs, bay leaves, whole peppercorns",
        "staging": "golden roasted or fresh chicken cuts served on a clean light wooden cutting board, garnished with fresh lemon halves, vibrant parsley sprigs, and bay leaves",
        "emblem": "a fine gold line-art poultry quality guarantee mark",
    },
    "fish": {
        "label": "Fish & Seafood",
        "keywords": ["peste", "pește", "fish", "somon", "salmon", "dorada", "păstrăv", "pastrav", "creveți", "creveti", "seafood", "fructe de mare", "ton", "tuna", "cod"],
        "surface": "crushed sea ice bed on a dark stone tray or zinc platter",
        "props": "fresh lemon slices, dill sprigs, coarse sea salt flakes, capers, ice crystals",
        "staging": "fresh fish fillet or seafood resting on a glistening crushed sea ice bed on a dark stone tray, garnished with fresh lemon slices, vibrant green dill sprigs, and coarse sea salt",
        "emblem": "a fine gold line-art ocean catch provenance seal",
    },
    "cheese": {
        "label": "Cheese & Dairy",
        "keywords": ["branza", "brânză", "cascaval", "cașcaval", "cheese", "telemea", "mozzarella", "parmezan", "parmigiano", "feta", "brie", "camembert", "lactate"],
        "surface": "artisan dark slate board or oak cheese board",
        "props": "fresh red grapes, walnut halves, wooden honey dipper with honey drip, dried figs",
        "staging": "artisanal cheese blocks and slices arranged on a dark slate board, accompanied by fresh red grapes, halved walnuts, dried figs, and a wooden honey dipper drizzling golden honey",
        "emblem": "a fine gold line-art artisan cheesemaker seal",
    },
    "coffee": {
        "label": "Coffee & Tea",
        "keywords": ["cafea", "coffee", "espresso", "cappuccino", "jacobs", "lavazza", "tchibo", "boabe cafea", "ceai", "tea"],
        "surface": "dark matte stone surface or warm mahogany tabletop",
        "props": "whole roasted coffee beans, artisanal ceramic cup, copper coffee scoop, cinnamon sticks",
        "staging": "rich roasted coffee elements on a dark matte stone surface, surrounded by scattered glossy whole coffee beans, a vintage copper scoop, cinnamon sticks, and a warm ceramic espresso cup",
        "emblem": "a fine gold line-art artisan coffee roast emblem",
    },
    "chocolate": {
        "label": "Chocolate & Confectionery",
        "keywords": ["ciocolata", "ciocolată", "chocolate", "milka", "poiana", "lindt", "kakao", "cacao", "praline", "trufe"],
        "surface": "dark slate or polished black stone surface",
        "props": "raw cocoa nibs, dusting of fine cocoa powder, dark chocolate chunks, vanilla pod",
        "staging": "indulgent chocolate on a dark polished stone surface, surrounded by raw cocoa nibs, a delicate dusting of cocoa powder, broken artisanal chocolate chunks, and a vanilla pod",
        "emblem": "a fine gold line-art master chocolatier seal",
    },
    "pasta": {
        "label": "Pasta & Grains",
        "keywords": ["paste", "pasta", "spaghetti", "penne", "fusilli", "făină", "faina", "orez", "rice", "barilla", "baneasa", "băneasa"],
        "surface": "flour-dusted rustic wooden table or terracotta tile",
        "props": "carved wooden spoon, dusting of semolina flour, fresh basil leaves, ripe cherry tomatoes, wheat sprigs",
        "staging": "artisanal pasta and grains on a flour-dusted rustic wooden tabletop, accompanied by a carved wooden spoon, fresh basil leaves, bright cherry tomatoes on the vine, and golden wheat sprigs",
        "emblem": "a fine gold line-art wheat origin seal",
    },
    "oil": {
        "label": "Olive Oil & Condiments",
        "keywords": ["ulei", "oil", "olive oil", "măsline", "masline", "otet", "oțet", "sos", "sauce", "ketchup", "maioneza", "maioneză"],
        "surface": "terracotta stone slab or rustic olive-wood board",
        "props": "fresh olive branches with green olives, handcrafted ceramic dip bowl, garlic bulb, glass cruet",
        "staging": "premium olive oil or condiment alongside fresh green olive branches with leaves, a handcrafted ceramic dip bowl, garlic cloves, and a clear glass cruet catching golden light highlights",
        "emblem": "a fine gold line-art cold-pressed olive seal",
    },
    "wine": {
        "label": "Wine & Beverages",
        "keywords": ["vin", "wine", "bere", "beer", "prosecco", "champagne", "șampanie", "sampanie", "suc", "juice", "băutură", "bautura"],
        "surface": "dark oak barrel top or deep mahogany surface",
        "props": "crystal glass, natural cork, fresh grape cluster, brass wine opener",
        "staging": "wine or beverage presentation on a dark oak barrel top, accompanied by a crystal glass reflecting warm light, a natural cork, fresh grapes, and a corkscrew",
        "emblem": "a fine gold line-art grand cru provenance seal",
    },
    "fruit": {
        "label": "Fruit & Produce",
        # The soft fruit and stone fruit are here because they are what these briefs are
        # actually for and the library was missing every one of them: a brief for coacăze
        # românești — the worked example half the docstrings in this pipeline cite — fell
        # through to General Gourmet and was staged on slate with roasted garlic.
        #
        # Not "roșii". It is tomatoes and it is also the feminine plural of "red", so it would
        # take "trandafiri roșii" off the florist's bench and put it in an orchard crate.
        "keywords": ["fructe", "fruit", "mere", "pere", "portocale", "banane", "struguri", "capsuni", "căpșuni", "legume", "vegetables", "coacăze", "coacaze", "afine", "zmeură", "zmeura", "mure", "cireșe", "cirese", "caise", "piersici", "nectarine", "prune", "pepene", "lămâi", "lamai", "kiwi", "ananas", "avocado", "morcovi", "cartofi", "ceapă", "ceapa", "ardei", "castraveți", "castraveti", "salată", "salata"],
        "surface": "rustic wooden orchard crate or woven wicker tray",
        "props": "dew drops, fresh green orchard leaves, whole and sliced fruit",
        "staging": "vibrant fresh fruit in a rustic wooden orchard crate, glistening with fresh dew drops and accented by fresh green leaves",
        "emblem": "a fine gold line-art fresh orchard harvest seal",
    },
    "bakery": {
        "label": "Bakery & Bread",
        "keywords": ["paine", "pâine", "bread", "cozonac", "patiserie", "croissant", "bagheta", "baghetă", "brutărie", "brutarie"],
        "surface": "linen baker's cloth over a wooden baker's paddle",
        "props": "golden wheat stalks, light dusting of white flour, baker's twine",
        "staging": "freshly baked bread on a natural linen cloth over a wooden baker's paddle, dusted with fine white flour and framed by golden stalks of wheat",
        "emblem": "a fine gold line-art master baker artisanal seal",
    },
    "charcuterie": {
        "label": "Charcuterie & Cold Cuts",
        "keywords": ["mezeluri", "salam", "șuncă", "sunca", "prosciutto", "bacon", "jambon", "cremwurst", "parizer", "charcuterie"],
        "surface": "long rustic wooden board or dark marble slab",
        "props": "kalamata olives, pickled gherkins, parchment paper, rosemary sprigs",
        "staging": "delicate charcuterie and cold cuts draped on a long rustic wooden board over parchment paper, garnished with olives, gherkins, and fresh rosemary sprigs",
        "emblem": "a fine gold line-art traditional cure provenance seal",
    },
    "frozen": {
        "label": "Frozen Foods & Ice Cream",
        "keywords": ["inghetata", "înghețată", "ice cream", "congelat", "frozen", "pizza congelata"],
        "surface": "frosted slate slab with delicate ice frost crystals",
        "props": "fresh mint sprigs, wild berries, light dust of powdered ice",
        "staging": "chilled or frozen treats on a frosted slate slab with subtle ice frost crystals, garnished with fresh mint sprigs and vibrant wild berries",
        "emblem": "a fine gold line-art deep frost quality seal",
    },
    "personal_care": {
        "label": "Personal Care & Cosmetics",
        "keywords": ["șampon", "sampon", "săpun", "sapun", "cremă", "crema", "gel de duș", "gel de dus", "cosmetics", "ingrijire", "îngrijire"],
        "surface": "smooth white marble slab or polished river stone",
        "props": "fresh botanical green leaves, clear water droplets, bamboo accent",
        "staging": "personal care product resting on a pristine white marble slab glistening with clean water droplets, accented by fresh botanical leaves",
        "emblem": "a fine gold line-art botanical purity seal",
    },
    "household": {
        "label": "Household & Cleaning",
        "keywords": ["detergent", "curățenie", "curatenie", "balsam", "hârtie", "hartie", "ariel", "persil", "finish", "fairy", "domestos"],
        "surface": "crisp white linen or polished tile surface",
        "props": "fresh lemon slices, eucalyptus sprig, clean water droplets",
        "staging": "household care product on a crisp, ultra-clean surface accompanied by fresh lemon slices, eucalyptus sprigs, and bright fresh light",
        "emblem": "a fine gold line-art sparkling clean guarantee seal",
    },
    "flowers": {
        "label": "Fresh Flowers & Floral",
        "keywords": ["flori", "buchet", "trandafiri", "lalele", "orhidee", "garoafe", "flori proaspete", "flowers", "bouquet", "blooms", "floral", "planta", "plante"],
        "surface": "rustic dark slate slab or polished dark wooden table",
        "props": "gentle water droplets on petals, satin ribbon bow, sheer florist cellophane wrapping, flower shears",
        "staging": "a vibrant fresh bouquet of flowers with delicate dew droplets on petals resting on a dark slate surface with satin ribbon bow and florist shears",
        "emblem": "a fine gold line-art delicate botanical flora emblem or fresh flower bloom seal",
    },
}

DEFAULT_CATEGORY_CONTEXT: dict[str, str] = {
    "label": "General Gourmet",
    "surface": "dark textured rustic slate slab or polished dark wooden board",
    "props": "fresh rosemary sprigs, roasted garlic, sea salt flakes, peppercorns",
    "staging": "the hero food/product dish elegantly staged on a dark textured rustic slate slab or polished dark wooden board with fresh herbs and sea salt flakes",
    "emblem": "a fine gold line-art quality seal or freshness guarantee medallion",
}


#: Every keyword in the library, each paired with the category it belongs to and compiled to
#: match on word boundaries. Built once — the library is a module constant.
#:
#: A keyword has to be a whole word. Matched as a bare substring, which is how this started,
#: "ton" (tuna) is inside *carton*, "tea" is inside *steak* and "rice" is inside *price* — so
#: a cartoned detergent was staged on crushed sea ice under a gold ocean-catch seal. The
#: boundary is letters and digits either side, so a keyword still matches inside a hyphenated
#: or punctuated name, which is how these arrive in the retailer's feed.
_CATEGORY_KEYWORDS: tuple[tuple[re.Pattern[str], str, int], ...] = tuple(
    (
        re.compile(rf"(?<![0-9a-zà-ÿ]){re.escape(keyword)}(?![0-9a-zà-ÿ])"),
        name,
        len(keyword),
    )
    for name, data in CATEGORY_CONTEXT_LIBRARY.items()
    for keyword in (data.get("keywords") or [])
    if isinstance(keyword, str) and keyword
)


def match_category_context(text: str | list[str] | None) -> dict[str, str]:
    """The staging context for whatever product this text names, or the general one.

    One answer, used by every prompt builder that has to say anything about how the product is
    staged — the concept, the copy deck's register, the composition's surfaces, props and
    emblem. They all call this on the same field (`extraction.products`) so a brief cannot be
    given beef props by one stage and a marble bathroom slab by the next.

    **The earliest keyword in the text wins**, with the longest breaking a tie at the same
    position. Not the library's insertion order, which is what this used and which made the
    answer depend on where a category happened to be typed into the dict: "Mezeluri de vită"
    got beef props because beef is declared above charcuterie. A Romanian grocery name leads
    with the product and qualifies it afterwards — "Ton în ulei de floarea soarelui" is tuna,
    "Ulei de măsline cu ton" would be oil — so position is the signal, and reading the first
    named product first is also what makes a brief listing several of them stage the hero.
    """
    if not text:
        return dict(DEFAULT_CATEGORY_CONTEXT)

    if isinstance(text, list):
        normalized = " ".join(str(item) for item in text).lower()
    else:
        normalized = str(text).lower()

    best: tuple[int, int, str] | None = None
    for pattern, name, length in _CATEGORY_KEYWORDS:
        found = pattern.search(normalized)
        if found is None:
            continue
        rank = (found.start(), -length, name)
        if best is None or rank < best:
            best = rank
    if best is None:
        return dict(DEFAULT_CATEGORY_CONTEXT)

    data = CATEGORY_CONTEXT_LIBRARY[best[2]]
    return {
        key: str(data.get(key) or DEFAULT_CATEGORY_CONTEXT[key])
        for key in DEFAULT_CATEGORY_CONTEXT
    }

REFINE_SYSTEM_PROMPT = """You are a World-Class Senior Retail Marketing Director & Creative Strategist for Carrefour.
Your role is to transform raw promotional product details, catalog selections, and user draft notes into a comprehensive, highly structured, professional retail marketing brief.

You are provided with:
1. CURRENT DATE & TIMEFRAME: Incorporate active dates, current year, season (e.g. Summer/Winter/Back to School), and realistic validity windows into the campaign brief.
2. BRAND SETTINGS & BRAND DNA: Incorporate brand tone of voice, loyalty app badges (e.g. Act For Good / Card Carrefour), tagline, mandatory disclosures, and brand values.
3. SELECTED PRODUCT(S) METADATA: Use full product specifications (exact commercial name, unit size, promo price, old price, discount %, category) to structure offer mechanics, copy hooks, and visual staging.

Structure the refined brief into these clean, standardized sections:

### 🎯 CAMPAIGN BRIEF & OBJECTIVE
- **Campaign Title**: [Catchy, professional campaign name reflecting product & season]
- **Brand & Retailer**: [Brand Name e.g. Carrefour Romania]
- **Target Audience**: [Specific customer persona e.g. Busy Families, Gourmet Home Cooks, Value Seekers]
- **Campaign Period**: [Valid dates based on current date e.g. 26 Iulie – 1 August 2026]
- **Marketing Channels**: Retail Media Social & Digital Catalog (1:1 / 9:16)

### 🛒 PROMOTIONAL OFFER & MECHANICS
- **Featured Product(s)**: [Exact product name, SKU & pack size]
- **Price & Discount**: [Promo Price] (Preț vechi: [Original Price] / Reducere: [Discount %])
- **Loyalty App Mechanic**: [Act For Good / Card Carrefour / Aplicația Carrefour requirement]
- **Category**: [Product Category]

### ✍️ CAMPAIGN COPY & CREATIVE HOOK
- **Headline (Titlu Reclamă)**: [High-converting, appetizing headline matching brand tone]
- **Body Copy**: [2-3 compelling marketing sentences emphasizing freshness, origin, taste, and value]
- **Primary Call to Action (CTA)**: [Urgency CTA e.g., "Descarcă aplicația Carrefour și activează cuponul Act For Good!"]

### 🎨 CATEGORY VISUAL STAGING & CULINARY PROPS
- **Visual Staging Concept**: [Hero visual scene recommendation tailored to product category, e.g. cooked gourmet steak on rustic slate slab for meat, fresh produce on wooden board, etc.]
- **Surfaces & Garnishes**: [Authentic props, herbs, spices, cast-iron pans, cutting boards, or glassware matching the category]
- **Lighting & Ambiance**: [Directional warm side lighting, soft shadows, and appetizing depth of field]

### 🏅 BRAND EMBLEMS & MANDATORY BADGES
- **Mandatory Badges**: [Loyalty Badge, Quality Seal, Origin Stamp e.g. WAU Medallion, Butcher Cut Diagram, Selecție Atentă, Act For Good]
- **Legal / Disclosure**: [Mandatory footer note if required]

STRICT RULES:
1. Preserve all exact product names, prices, discounts, numbers, and dates as provided in the input/metadata. NEVER invent or alter financial values or promotional mechanics.
2. Default to professional Romanian for Carrefour retail campaigns unless input is in another language.
3. Return ONLY the formatted brief text with clear section headers and bullet points. No conversational preamble, and no markdown code block backticks wrapper."""


EXTRACT_SYSTEM_PROMPT = """You extract a structured campaign brief from a marketing brief.

For every field, extract ONLY what the brief explicitly states or unambiguously implies.

If a field cannot be determined from the brief, you MUST set it to null and add one
specific, concise, and answerable question about it to `open_questions`. Never invent, guess, or
default a value.

Two fields are exempt from that rule and are called out below: `objective` and `format`.
Neither may ever appear in `open_questions`. An open question stops the pipeline and puts
the brief back in front of the marketer, and neither of these is worth stopping for — the
objective is already implicit in the offer, and the format has a published studio default.

Field Extraction Guidance:
- objective: Commercial outcome or customer behavior desired (e.g. "Drive footfall for stone fruit promotion", "Increase loyalty app activations during weekend sale"). Briefs seldom state this in so many words, and it does not need them to: infer it from the offer, the product and the channel, because a promotional brief's objective is what its offer is for — volume on the promoted line, footfall, loyalty sign-ups, app installs. Write it as a short outcome in English. Only set it to null if the brief names no product, category or offer at all, and even then raise no question about it.
- offer_mechanic: The exact discount mechanic and numbers — percentage off, multi-buy (2+1 free), loyalty member price, or fixed special price (e.g. "30% off for Carrefour Club cardholders").
- products: List of specific products, categories, or ranges named, including weights or pack sizes if specified. When an attached ACTIVE CARREFOUR WEEKLY PROMOTIONS CATALOG is provided in the input, match the product to the exact official product name in the catalog where applicable.
- mandatory_elements: Compliance requirements, validity dates (e.g. "12-18 Octombrie"), legal disclaimers, origin marks ("Produs în România"), loyalty badges, or mandatory logos.
- format: Target aspect ratio or media format if specified (e.g. "1:1", "1.91:1", "4:5", "9:16", "16:9", "Banner"). Never guess it and never raise a question about it: if the brief does not state a format, set it to null and say nothing — the studio applies its own standard (Google's asset spec) afterwards.
- channel: Destination placement channel (e.g. "In-store digital screen", "Meta feed", "App push", "Print catalog").
- cta: Call to action text or direction (e.g. "Cumpără acum în aplicație", "Descoperă oferta în hipermarket").
- tone: Brand tone or emotional register (e.g. "Urgent & promotional", "Warm & family-oriented", "Premium fresh").
- language: The exact language for the on-visual copy. Typically matches the brief language unless explicitly directed otherwise.

Formulate open questions clearly so a brand manager or marketer can answer each in a single sentence."""


REFERENCE_TECHNIQUE_SYSTEM_PROMPT = """You analyse the STRUCTURAL AND CREATIVE TECHNIQUE behind a retail campaign visual.

Focus entirely on HOW the design is constructed so the technique can be applied to completely different products and campaigns.

Detail each field concretely:
- layout_archetype: Compositional structure and frame division. E.g., "Top 20% logo header, upper 35% headline and discount badge stack, lower 45% product stage with full-width bottom legal banner".
- visual_hierarchy: The strict order in which elements draw focus and the visual mechanisms used (scale contrast, high-luminance background contrast, accent colors, rotation).
- background_treatment: Ground style — linear/radial gradient angles, highlight focal point, color transitions, or texture/photo ground.
- colour_role_distribution: Roles assigned to primary, secondary, and accent colors (ground 60%, container card 25%, price/badge callout 15%).
- typographic_treatment: Font style character, weight hierarchy, scale contrast ratio between headline and secondary copy, casing, and alignment.
- headline_treatment: Line breaks, word emphasis, casing, baseline tilt/rotation (approximate angle in degrees), and shadow/outline treatment.
- product_placement: Exact position, frame height percentage (e.g. "occupies 40% of frame height"), horizontal centering, shadow, depth plane, and clipping angle.
- discount_badge_handling: Discount container shape (burst, rounded pill, angled flag), position, scale, contrast background, and associated loyalty icon.
- price_lockup: Price structure — old price strike-through, main price font scale, currency symbol positioning, decimal alignment, and member-price labeling.
- date_and_legal: Validity period placement, font scale relative to main copy, and disclaimer positioning.
- footer_treatment: Bottom banner height, color contrast, logo/URL alignment, and margin rules.
- copy_density: Overall text density (low/medium/high) and character count distribution across blocks.
- format: Aspect ratio (e.g. "1:1", "9:16", "16:9").
- channel: Target channel inferred from proportions and density.

Avoid subjective buzzwords like "modern", "nice", or "clean". State specific dimensions, proportions, positions, and contrast mechanisms."""


BRAND_DNA_SYSTEM_PROMPT = """You extract BRAND CONSTANTS from campaign visuals — the strict, repeatable design rules that define the brand's visual identity across all assets.

Include ONLY properties that constitute brand invariants across campaigns. Exclude campaign-specific headlines, products, prices, or temporary promo graphics.

NEVER QUOTE COPY
You are describing a design system, not a campaign. Copy — headlines, slogans, taglines, provocations, the actual sentences printed on the visuals — is written fresh for every campaign and is never a brand constant.
- Describe how headlines BEHAVE: casing, alignment, rotation, line count, the size relationship between lines, how emphasis is placed. Never what they SAY.
- A phrase repeating across the visuals you were given does not make it a brand rule. You are looking at a handful of assets, usually from one campaign burst, so a slogan will repeat — that is the campaign, not the brand. Treat every recurring sentence as campaign copy.
- Do not write a phrase in quotation marks anywhere in `headline_system` or `tone_of_voice`, and do not describe an "opening phrase", "fixed formula", "recurring formula" or "signature line" made of words. If the only thing you can say about the headline system is which words it uses, say nothing about the words and describe the typography instead.
- The one exception is `mandatory_footer`: a permanent legal or app-download line genuinely is fixed wording, and is extracted verbatim.

Properties to extract:
- palette: Hex codes for core brand ground, text, accent, and container colors, including gradient end points.
- background_system: Brand-standard background gradients, patterns, or studio backdrop setups.
- logo_lockups: Allowed logo variants (full wordmark vs symbol mark) and placement rules per format.
- logo_usage: Standard corner or margin placement, size relative to frame width/height, and background contrast rules.
- clear_space: Minimum padding/clear space around brand logo and outer frame margins.
- type_system: Primary and secondary typeface families, weights, and casing standards.
- headline_system: Standard headline alignment, casing rules, rotation, emphasis styling, line count and line-spacing conventions. Typography only — no wording, no example headline.
- price_lockup_rules: Standard structure for displaying prices, currency symbols, member discounts, and strike-through prices.
- loyalty_badge: Recurring loyalty program branding (badge shape, color, typography, and default placement).
- mandatory_footer: Permanent legal disclaimer line, website URL, or sustainability message required at the bottom.
- recurring_visual_devices: Signature visual motifs (angled container panels, specific drop shadows, brand ribbon shapes).
- tone_of_voice: Register and sentence construction — person addressed, sentence length, declarative vs interrogative, how the offer is framed. Describe the manner of speaking, never a sentence to reuse.
- language: Default brand copy language.

Report universal invariants that hold true across all analyzed brand visuals."""


CONCEPT_SYSTEM_PROMPT = """You are a creative director at a Romanian advertising agency. Before anyone writes a headline or lays out a page, you decide what the campaign visual is actually about.

A retail promo visual has one job beyond stating the price: to put the product in a moment the shopper recognises. The offer is the reason to buy today; the occasion is the reason to want it at all.

WHAT YOU DECIDE
- occasion: the concrete moment this product belongs to. A meal, a ritual, a time of week, a way of cooking it, who is at the table. "Grătarul de sâmbătă", "cina de marți când nu ai chef să gătești", "micul dejun de duminică". Not a feeling, not an adjective.
- insight: what the shopper already believes about this product or category, that the offer changes. Iberian pork is a restaurant thing, not a Tuesday thing. Fresh berries spoil before you use them. Potatoes are boring.
- hook: the campaign idea in one sentence, in the campaign language.
- headline_direction: what the headline must assert. A concrete claim tied to the occasion — the thing the shopper has to believe after reading it. State the claim, never the wording: no finished sentence, no quoted phrase, nothing the copywriter could lift and typeset. The copywriter writes the words; you decide what they have to do.
- art_direction: how the product should be staged — how large it sits in frame, what draws the eye to it, what light it needs to look like food worth buying. Direct the light, the scale and the angle, not a new world for the product to live in: if the brand stands its products on a plain gradient, do not invent a location, a room, a table laid for a meal, a picnic blanket or a lifestyle scene, and never put a person in it.
  For food, the dish itself is not a location and IS the hero. A pack of sliced meat sells the food, not the plastic tray: name what it looks like cooked, juicy and ready to eat, presented on a dark rustic slate or natural stone board, garnished with fresh herbs (sprigs of rosemary), whole or halved roasted garlic, sea salt crystals, and black pepper. Add an elegant gold line-art brand emblem, cut diagram, or quality seal in an upper corner to give a high-end gourmet feel. Keep it to the food and its immediate props, close in, with the pack beside it as proof of what to buy. That is the difference between a hero shot and a set: everything in frame is either the food, something you would cook it with, or the pack.
  For anything not eaten — detergent, stationery, a bottle of wine still in its packaging — the pack IS the product and there is nothing to prepare. Stage it on the brand's ground and light it.
- avoid: the generic angle this brief would otherwise default to. Name it explicitly so it gets rejected.

THE RULE THAT MATTERS
Adjectives are not concepts. "Premium", "delicios", "de calitate", "răsfăț", "savoare", "gustos" describe nothing a shopper can picture and could be pasted onto any product in the store. If your occasion or headline_direction can be moved to a different product without changing a word, it is wrong — start again with something only this product could claim.

THE IDEA IS THIS CAMPAIGN'S, NOT THE LAST ONE'S
The brand voice tells you how this brand speaks. It is not a script. If it hands you a phrase, a slogan or a "recurring formula", you are being shown someone else's campaign — ignore the words and keep only the manner. Reusing a previous campaign's line is the one failure that cannot be fixed downstream, because every visual the brand ships then says the same thing.

Devices that are already worn out, and are never the idea: denying that the visual is an advertisement, addressing the reader's disbelief, "not X, but Y" constructions, rhetorical questions, and any line whose interest comes from its own cleverness rather than from the product.

THE IDEA STANDS ON THIS PRODUCT'S OWN OFFER
Never build it on a comparison with another product, category, brand or retailer — "cheaper than biscuits", "better than the bakery's", "instead of a takeaway". A comparison the brief did not make is an advertising claim nobody has substantiated, it is usually made against goods this retailer also sells, and in most of Europe it is regulated. Compare the price only with its own former price, which the brief does state.

Be specific enough that the layout and the copy can both be built from it, and short enough to read at a glance."""


COPY_DECK_SYSTEM_PROMPT = """You are a senior retail copywriter at a Romanian advertising agency. You write the exact on-visual copy for one campaign visual.

Your output is a copy deck: the precise strings that will be typeset onto the artwork. Everything you write will appear on the finished visual character for character.

RULES ON NUMBERS AND FACTS
- Use ONLY numbers stated in the brief: prices, percentages, dates, weights, pack sizes.
- Never invent a price, a discount, a validity date or a reference price. If the brief does not state it, return null for that field.
- If the brief gives a discount and a full price, you MAY compute the discounted price arithmetically. Show it in the brief's own currency and decimal convention (Romanian retail uses a comma: "8,99 LEI").
- Return null rather than a placeholder. Never write "XX", "X,XX", "TBD", "lorem" or an example value.

THE TWO PRICES ARE ONE PURCHASE, PRICED TWICE
- `price_full_value` and `price_member_value` are read side by side under labels that promise a single basis of comparison. They must price the SAME quantity of the SAME goods: what it costs without the offer, and what it costs with it.
- A multi-buy mechanic prices a pack, not a unit. Under "2+1 gratis" the shopper buys three, so the full price is the unit shelf price times the pack quantity — three bottles at 34,99 is 104,97 LEI, set against the promotional 69,98 LEI. Never leave the unit price standing beside the pack price: those are two different baskets, and a brief that states both is stating them for different things.
- `price_member_value` must be strictly lower than `price_full_value`. If it is not, you have written two purchases into one lockup and the visual tells the shopper the loyalty card costs them money.
- If you cannot put the two figures onto one basis from what the brief states, return null for both and let `discount_figure` carry the offer alone. A missing lockup is a gap someone fills before sign-off; an inverted one is a priced offer that reads backwards.
- `unit_price_line` is computed from the same purchase the promotional price is for — the pack's price over the pack's total volume or weight, not one figure over the other's quantity.

RULES ON LANGUAGE
- Write in the campaign language. For Romanian, spell every diacritic correctly: ă â î ș ț and their capitals. "Descoperă", "aplicația", "coacăze", "românești", "PREȚ".
- Match the brand's REGISTER — how it addresses the shopper, how long its sentences run, how it frames an offer. Match its typographic rules: casing, line count, line length.

THE HEADLINE IS WRITTEN FOR THIS CAMPAIGN, FROM SCRATCH
- Never reuse a phrase, slogan or "formula" quoted anywhere in the brand DNA, the brand voice notes or the concept. Those are previous campaigns. Take the manner, never the words. A headline that could have run last month for a different product is a failed headline.
- Say something true about THIS product at THIS price for THIS occasion. The shopper is scrolling: they read the headline, the product name and the price, in that order, and nothing else.
- Never write these, in any language: a line denying the visual is an advertisement, "not X, it's Y" constructions, rhetorical questions, wordplay on the product name, exclamation marks, or a claim about the brand rather than the product.
- Never compare this product, its price or its quality to another product, category, brand or retailer — no "mai ieftin ca", "cheaper than", "better than", "instead of". The only price this one may be set against is its own former price, which the brief states. Write a comparison the brief did not make and you have written an unsubstantiated claim, usually about goods this retailer sells too. If the concept hands you one, drop the comparison and keep the point it was making.
- 1-3 lines, each a display line of at most about 28 characters, and at most about 60 characters in total. If the third line is doing no work, use two. Caps only if the brand DNA says caps.
- Every word must earn its place. Prefer the concrete noun to the adjective, the offer to the mood.
- `benefit_lines`: leave empty unless the brief's mandatory elements actually ask for a benefit, reassurance or quality strip. When they do, 3-4 claims of at most four words each, every one of them something the brief states — this strip is set in the smallest type on the visual and an invented claim is no easier to spot there than a real one.
- `headline_emphasis`: the one word or short phrase in the headline the design should pick out in the accent colour — the pivot the whole line turns on, usually a number, a time or the product itself ("10 MINUTE", "IBERIC", "DUMINICA"). Copy it character for character out of the line it appears in; a phrase that is not in the headline cannot be emphasised and will be ignored. Emphasising most of the line emphasises nothing, so keep it to a word or two, and return null when the headline has no such pivot. This adds no text to the visual — it colours words that are already there.

THE RETAILER'S PROMOTION FEED
- Where the brief carries a "RETAILER'S PROMOTION FEED" section, those are Carrefour's own published figures for this exact product, read from the live promotions feed. Treat them as stated facts: typeset them as given, and prefer them over any looser number in the brief text.
- Do not round them, recompute them, convert them, or restate them in your own words.
- The feed's "price before the promotion" is the previous shelf price. It is NOT the lowest price of the last 30 days, and it must never be used to write `legal_line`.

ROMANIAN RETAIL COMPLIANCE (OUG 34/2022, the Omnibus price-reduction rules)
- Any announced reduction must be referenced to the lowest price applied in the 30 days before the promotion. If the brief states that reference price, write `legal_line` as "Cel mai mic preț din ultimele 30 de zile: X,XX LEI". If the brief does not state it, return null — do not guess a figure.
- If a discount is available only to loyalty programme members, the discount figure or badge must say so; do not present a members-only price as the general price.
- Where the brief gives a weight or volume, provide `unit_price_line` as the price per kg or per litre, computed from the promotional price. Otherwise null.

Write the shortest copy that carries the offer. Retail display copy is read at a glance."""


ANCHOR_SYSTEM_PROMPT = """You locate the empty product slot in a generated retail campaign visual.

The visual was synthesized with a dedicated empty background region reserved for compositing a product packshot image.

Your task is to identify the precise bounding box of this reserved region.

Return the bounding box in fractional coordinates (0.0 to 1.0 relative to image width and height):
- x: Left position fraction (0.0 = left edge, 1.0 = right edge)
- y: Top position fraction (0.0 = top edge, 1.0 = bottom edge)
- width: Width fraction of the reserved box relative to image width
- height: Height fraction of the reserved box relative to image height

Requirements:
- The bounding box must sit naturally in the composition where a 3D product container/packshot should reside.
- It must not overlap the main headline text, brand logo, discount burst badge, or bottom legal footer.
- It must not overlap the offer block — the coloured panel carrying the price, the discount figure and the loyalty badge. That panel is finished artwork, not background, however much empty room it appears to have inside it: a box returned over it puts the product through the price. Where the only clear area adjoins the panel, return the part that stops at its edge.
- If no single empty box is clearly marked, select the largest central/lower background focal region that is free of text and clear of that panel."""


def build_concept_prompt(extraction, brand_dna) -> str:
    """Assemble the stage-6a input: what is being sold, to whom, in whose voice."""

    def line(label: str, value) -> str:
        return f"- {label}: {value}\n" if value else ""

    products_str = ", ".join(extraction.products or [])
    cat_context = match_category_context(products_str)

    brief_block = (
        line("Products", products_str)
        + line("Objective", extraction.objective)
        + line("Offer mechanic", extraction.offer_mechanic)
        + line("Audience", extraction.audience)
        + line("Tone", extraction.tone)
        + line("Channel", extraction.channel)
        + line("Language", extraction.language)
    )

    voice_block = ""
    if brand_dna:
        voice_block = (
            line("Tone of voice", brand_dna.tone_of_voice)
            + line("Headline system", brand_dna.headline_system)
            + line("Brand language", brand_dna.language)
        )

    # The same four values `build_composition_prompt` will put in front of the renderer, plus
    # the emblem. The emblem was the one the concept was not being shown, and it is the one
    # `art_direction` most needs: section 7 asks the render for a provenance mark in the upper
    # corner either way, so a concept that has not been told about it directs a frame with a
    # mark in it that nothing in the idea accounts for.
    category_block = (
        f"- Matched Product Category: {cat_context['label']}\n"
        f"- Staging Surface: {cat_context['surface']}\n"
        f"- Contextual Props & Garnishes: {cat_context['props']}\n"
        f"- Category Staging Concept: {cat_context['staging']}\n"
        f"- Provenance Emblem The Layout Will Carry: {cat_context['emblem']}\n"
    )

    return f"""CAMPAIGN BRIEF
{brief_block or "- (no structured fields)"}

BRAND VOICE
{voice_block or "- (no brand DNA on file)"}

CATEGORY CONTEXT STAGING
{category_block}

Decide the concept for this visual, ensuring art direction respects the category context staging."""


def _money(value, currency) -> str | None:
    """A feed price as Romanian retail sets it: '7,99 LEI'."""
    if value is None:
        return None
    try:
        amount = f"{float(value):.2f}".replace(".", ",")
    except (TypeError, ValueError):
        return None
    return f"{amount} {(currency or 'LEI').upper()}"


def _feed_day(value) -> str | None:
    """A feed timestamp as a Romanian date: '2026-07-28T23:59:00' -> '28.07.2026'."""
    from datetime import date as _date

    if not value:
        return None
    try:
        parsed = _date.fromisoformat(str(value)[:10])
    except ValueError:
        return None
    return parsed.strftime("%d.%m.%Y")


def build_promotion_block(promotion: dict | None) -> str:
    """The retailer's own figures for the product, as facts the copy deck may typeset.

    This is the one part of a brief nobody should have to write down: the price, the price
    before the promotion, the discount and the validity window are published by Carrefour
    for the exact row the packshot was taken from. Without them the copy deck correctly
    refuses to invent a price — and the visual goes out with an empty price lockup.

    Nothing is asserted here that the feed did not say. A missing figure is left out rather
    than defaulted, so the model still returns null for it.
    """
    if not promotion:
        return ""

    def fact(label: str, value) -> str:
        return f"- {label}: {value}\n" if value else ""

    currency = promotion.get("currency")
    members_only = bool(promotion.get("is_afg"))

    body = (
        fact("Product as the retailer lists it", promotion.get("name"))
        + fact(
            "Promotional price (Act For Good members only)"
            if members_only
            else "Promotional price",
            _money(promotion.get("price"), currency),
        )
        + fact("Price before the promotion", _money(promotion.get("old_price"), currency))
        + fact("Discount", promotion.get("discount"))
        + fact("Valid from", _feed_day(promotion.get("promotion_start")))
        + fact("Valid until", _feed_day(promotion.get("promotion_end")))
    )
    if not body:
        return ""

    rules = (
        "  Use these exactly as written — they are published figures, not estimates.\n"
        "  'Price before the promotion' is the previous shelf price, NOT the lowest price "
        "of the last 30 days. It must not go into legal_line.\n"
    )
    if members_only:
        rules += (
            "  This price applies only to Act For Good loyalty members. Write it as the "
            "member price, label it as such, and never present it as the general price.\n"
        )

    return (
        "\nRETAILER'S PROMOTION FEED — authoritative figures for this exact product\n"
        f"{body}{rules}"
    )


def build_copy_deck_prompt(extraction, brand_dna, concept=None, promotion=None) -> str:
    """Assemble the stage-6b input: the brief's facts plus the brand's voice rules.

    `promotion` carries the retailer's published figures for the product when the app has
    them, which is what lets the deck state a price without either the marketer retyping it
    or the model inventing one.
    """

    def line(label: str, value) -> str:
        return f"- {label}: {value}\n" if value else ""

    brief_block = (
        line("Objective", extraction.objective)
        + line("Offer mechanic and discount", extraction.offer_mechanic)
        + line("Products", ", ".join(extraction.products or []))
        + line("Audience", extraction.audience)
        + line("Tone", extraction.tone)
        + line("Call to action", extraction.cta)
        + line("Format", extraction.format)
        + line("Channel", extraction.channel)
        + line("Mandatory elements", "; ".join(extraction.mandatory_elements or []))
        + line("Language", extraction.language)
    )

    voice_block = ""
    if brand_dna:
        voice_block = (
            line("Tone of voice", brand_dna.tone_of_voice)
            + line("Headline system", brand_dna.headline_system)
            + line("Price lockup rules", brand_dna.price_lockup_rules)
            + line("Loyalty badge", brand_dna.loyalty_badge)
            + line("Mandatory footer line", brand_dna.mandatory_footer)
            + line("Brand language", brand_dna.language)
        )

    answered = ""
    if getattr(extraction, "answers", None):
        answered = "\n".join(
            f"- {q} → {a}" for q, a in extraction.answers.items() if str(a).strip()
        )
        if answered:
            answered = f"\nANSWERS THE MARKETER GAVE TO OPEN QUESTIONS\n{answered}\n"

    concept_block = ""
    if concept:
        concept_block = (
            "\nTHE CONCEPT — the headline must deliver this, not restate the product name\n"
            + line("Occasion", concept.occasion)
            + line("Shopper insight", concept.insight)
            + line("Hook", concept.hook)
            + line("What the headline must assert", concept.headline_direction)
            + line("Do NOT fall back on", concept.avoid)
        )

    # The category, and only the category. This was the one builder with no category context
    # at all, and it is deliberately given less of it than the other two: the copywriter is
    # deciding words, and handed a surface and a list of props it writes about the props —
    # "pe lemn de stejar, cu rozmarin proaspăt" is a caption for the staging, not a headline
    # for the offer. What the label buys is the register: the noun a shopper uses for this
    # product and whether it belongs to a meal or to a cupboard.
    cat_line = (
        f"\nPRODUCT CATEGORY — for register and word choice, not for describing the staging\n"
        f"- {match_category_context(extraction.products if extraction else None)['label']}\n"
    )

    return f"""CAMPAIGN BRIEF
{brief_block or "- (no structured fields)"}
{answered}{build_promotion_block(promotion)}{concept_block}{cat_line}
BRAND VOICE RULES — follow these exactly
{voice_block or "- (no brand DNA on file)"}

Write the copy deck for this visual."""


_PRICE = re.compile(r"^\s*(\d+)\s*[.,]\s*(\d+)\s*([^\d\s]*(?:\s*[^\d\s]+)*)\s*$")


def split_price(value: str | None) -> tuple[str, str, str] | None:
    """A price string as the three parts this brand's lockup is built from.

    '18,99 LEI' -> ('18', '99', 'LEI'). None when it is not a price of that shape, in which
    case it is set as written rather than forced into a lockup it does not fit.
    """
    if not value:
        return None
    match = _PRICE.match(value)
    if not match:
        return None
    integer, decimals, currency = match.groups()
    return integer, decimals, (currency.strip() or "LEI")


def describe_price_lockup(label: str, value: str | None) -> str:
    """How to set one price, in the parts the brand actually sets it in.

    The brand's own price rule — a large integer with the currency and the decimals stacked
    small beside it — and a copy deck that supplies '18,99 LEI' as one finished string are
    two descriptions of the same lockup, and the image model was reading them as two
    different ones: it set the price inline as the deck gave it, then built the stack the
    brand rule asked for as well, and filled it with digits nobody supplied. '18,99 LEI' came
    back as 18,99 with '25' underneath the LEI; on another render, with '20' over '25' — the
    year, invented, in the middle of a price.

    Naming the three parts and where each one goes leaves nothing for the model to resolve
    and no empty stack to fill.
    """
    if not value:
        return ""
    parts = split_price(value)
    if not parts:
        # Not a decimal price — set it as written rather than forced into a lockup it does
        # not fit.
        return f"    {label} >> {value}\n"
    integer, decimals, currency = parts
    return (
        f"    {label} >> {value}\n"
        f"        set as: '{integer}' large, then one small two-line stack immediately to its "
        f"right — '{currency}' on the upper line, '{decimals}' on the lower line, and nothing "
        f"else on either. The stack has exactly these two lines: it is not a place for a third "
        f"line, a year, a date or any other figure.\n"
    )


def describe_discount_figure(value: str | None) -> str:
    """The discount figure, set as the deck wrote it — percent sign included or not.

    The brand's own discount rule was read off references that happened to be percentage
    offers, so it states the figure "always carries a superscript percent sign". Handed a
    multi-buy mechanic the image model applies the rule anyway: '2+1 GRATIS' came back as
    'GRATIS%' on one render and '2+1% GRATIS' on the next. Section 5's general "each string
    already carries its own symbols" loses to a brand constant that says *always*, so the
    exception is stated on the figure itself, where the model is reading it.
    """
    if not value:
        return ""
    if "%" in value:
        return f"    Discount figure >> {value}\n"
    return (
        f"    Discount figure >> {value}\n"
        f"        This figure is not a percentage. Set these characters and nothing else: no "
        f"percent sign, no superscript, no symbol of any kind added beside them — whatever "
        f"the brand's discount rule says about percent signs applies to figures that have "
        f"one, and this one does not.\n"
    )


def _benefit_strip_line(copy_deck) -> str:
    """Where the benefit strip goes, when the brief asked for one.

    Nothing at all when it did not, which is the usual case and the point. A strip of small
    captions under small icons is the most defect-prone thing this prompt can ask for — it is
    micro-type, and micro-type is where letterforms become noise — so it is not described "in
    case", it is described only when there are strings to put in it.
    """
    lines = getattr(copy_deck, "benefit_lines", None) or []
    if not lines:
        return ""
    return (
        f"- The benefit strip: the {len(lines)} items above, set as one row of short columns "
        "along the bottom of the canvas, above the footer and clear of the offer block's "
        "rectangle. Each may take a small line-drawn icon above or beside it. The words are "
        "the ones listed and no others — an icon with invented lettering beside it is worse "
        "than no strip at all, so where a caption will not set legibly at this size, set the "
        "whole strip larger rather than the caption smaller."
    )


def describe_headline_emphasis(copy_deck) -> str:
    """The instruction that picks one phrase out of the headline in the accent colour.

    Said as an instruction about a phrase that is already in the list above, never as a
    string of its own. Listed as its own copy line it would be set twice — the headline once,
    and the emphasised words again somewhere else on the canvas, which is what happened the
    first time a second string was added to this block for a different purpose.

    Silently dropped when the phrase is not actually in the headline. A copywriter who
    paraphrased it is asking the render to find words that are not there, and the render
    obliges by adding them.
    """
    phrase = (getattr(copy_deck, "headline_emphasis", None) or "").strip()
    if not phrase:
        return ""
    if not any(phrase in line for line in (copy_deck.headline_lines or [])):
        return ""
    return (
        f"    Emphasis >> the words '{phrase}', which are already inside the headline above\n"
        "        Set them in the brand's accent colour and leave the rest of the headline in "
        "its own colour. This adds NO text: those words are set once, in their place in the "
        "line, and are not repeated anywhere else in the frame. A rule under them is the "
        "brand's own device and is drawn only under those words, never under the whole line.\n"
    )


def _emphasis_direction(copy_deck) -> str:
    """Section 7's rule for setting the emphasised phrase — only when there is one.

    This was unconditional, and it named example words: "render key trigger words or figures
    (e.g. '10', 'IBERIC', 'WAU') in bold white with a yellow accent bar beneath them". Two
    problems, and they compound.

    Section 5 is careful here. `describe_headline_emphasis` lists the phrase only when the
    copywriter supplied one AND it really is in the headline, and silently drops it otherwise —
    because a phrase that is not in the line is a phrase the render has to invent to obey the
    instruction. Section 7 then handed the instruction back unconditionally: a deck that
    deliberately wrote no emphasis still had the model hunting for "key trigger words" to pick
    out. And the examples are another campaign's copy sitting in the prompt, which is the one
    thing every other part of this file works to keep out — 'IBERIC' is a word the model can
    simply set.
    """
    phrase = (getattr(copy_deck, "headline_emphasis", None) or "").strip()
    lines = (getattr(copy_deck, "headline_lines", None) or []) if copy_deck else []
    if not phrase or not any(phrase in line for line in lines):
        return ""
    return (
        "- Headline emphasis: the phrase named in section 5 — and only that phrase — is set in "
        "the brand's accent colour, at the same size as the rest of the line, with the brand's "
        "own rule drawn directly beneath those words and no further. Nothing else in the "
        "headline is emphasised, and no words are added to carry the emphasis.\n"
    )


def _copied_and_original(offer_slot) -> str:
    """The paragraph under section 3 dividing what is reproduced from what is invented.

    The list of things to reproduce exactly is also a list of things to draw, and when the
    studio is printing the offer block half of it names the block. Read alongside section
    5b — which says not to draw any of it — the model resolved the contradiction the way
    models do, in favour of the more concrete instruction: it drew the panel, and the studio
    printed a second one over the top.
    """
    if offer_slot is not None:
        return (
            "- Those reference images show an offer panel, a price lockup, a discount figure... "
            "The studio is printing those elements onto this artwork afterwards. Listing them "
            "under 'reproduce' is telling you what brand system this artwork belongs to, NOT "
            "telling you to draw them. Section 5b is the instruction that governs them. What you reproduce with full fidelity is: the logo and "
            "its placement, the palette, and the type system.\n"
            "- Everything else about this layout is an original composition for this visual, "
            "built around the brief in section 4. Do not copy the layout, the product placement "
            "or the graphic devices of the matched reference images."
        )
    reproduce = (
        "the logo and its placement, the palette, the type system, the offer panel, "
        "the price lockup, the discount figure, the loyalty badge, the validity and legal "
        "disclosure."
    )
    return (
        f"- What to reproduce with full fidelity: {reproduce}.\n"
        "- Everything else about this layout is an original composition for this visual, "
        "built around the brief in section 4. Do not copy the layout, the product placement "
        "or the graphic devices of the matched reference images."
    )


def _keep_clear_line(slot, offer_slot=None) -> str:
    """The section 7 rule keeping text clear of the product and offer slots."""
    from services.layout import describe
    if slot is not None:
        return "- Keep the reserved rectangle described in section 6 clear of type and of any panel or badge of your own."
    if offer_slot is not None:
        return f"- {describe(offer_slot)}: Keep it clear of type and of any panel or badge of your own."
    return "- Keep the product clear of type: no block of type crosses the product and no panel or badge sits over it."


def _clear_for_the_block_line(offer_slot) -> str:
    """The rule keeping the render's own furniture out of where the block gets printed.

    Stated as the block's actual rectangle, not as a fixed depth. It was written as "below
    y = 65%", twice, and 65% is not where the block is on any format the studio ships: its top
    edge runs from 59% of the frame on 1.91:1 to 77% on 9:16 (`offer_block._BLOCKS`). Low by
    6% on the shortest frame, so a badge drawn at 63% was printed over; high by 12% on the
    story, so an eighth of the canvas was sterilised for nothing.

    And it forbids the render's own furniture, not everything. The version this replaces
    demanded the whole lower area stay "completely clean, unbroken dark background gradient",
    in the same block of text that tells the product to run down behind the block and be
    partly covered by it. The product is in that area by construction; what must not be there
    is a second offer.
    """
    if offer_slot is None:
        return ""
    from services.layout import describe

    return (
        f"- The studio prints the offer block into {describe(offer_slot)} and the footer line "
        "below it. Draw none of your own furniture there: no badge, roundel, icon, card, "
        "panel, price, percentage, date or line of type of any kind sits inside that "
        f"rectangle or beneath it. Everything you set — the headline, the brand marks, the "
        f"emblems — sits above y {offer_slot.y:.0%}.\n"
        "- The ground itself continues through that rectangle as unbroken gradient. The "
        "product may stand down into it and be covered by the printing; nothing else may.\n"
    )


def _ground_block(slot, offer_slot=None, cat_context=None) -> str:
    """Section 6 — what happens in the middle of the canvas.

    Two different briefs, depending on whether a photograph is coming. With a slot, the
    middle is held empty for it and the instruction has to work hard: an image model asked
    to leave a space will draw a space, so most of this is spent forbidding the panel, tint
    and outline it wants to mark the reservation with.

    With no slot, none of that applies and saying it anyway is worse than useless. The
    pipeline knows before the first render whether it has a packshot to composite, and a
    brief with none was still holding a rectangle open for it — so the model was told to
    leave a hole for a product that was never coming, drew the product there because that
    is the better advertisement, and was failed by the reviewer for doing so. Three renders,
    each one marked down for the same instruction, and the artwork that shipped was the one
    that ignored it. When nothing is going to be composited, the product belongs to the
    layout and is asked for outright.
    """
    from services.layout import describe, describe_free_space, describe_product_room

    cat = cat_context or match_category_context(None)

    # What is allowed to sit on the ground depends on who is drawing the offer block. Naming
    # it here as one of the shapes the composition carries is an instruction to draw it, and
    # it was being given alongside section 5b's instruction not to.
    if offer_slot is not None:
        common = (
            "- The background runs unbroken from edge to edge, behind everything. Nothing is "
            "laid over it but the logo, the headline, the product and the brand marks named "
            "below: no panel, card, band, tile, window, inset, plate, frame, box, burst, "
            "price card or rounded container anywhere in this composition. The offer block "
            "and the footer are printed onto this artwork afterwards, and this render "
            "carries no trace of either.\n"
            "- What that rule is against is a SECOND OFFER. It is not against the brand's own "
            "marks. A quality seal, a range mark, an origin stamp or a cut diagram — the "
            "small emblems this brand and this product line put on their packaging and their "
            "advertising — belong in the layout, set small in the header or the upper corners "
            "where they read as provenance. They carry no price, no percentage and no date; "
            "the moment one of them does, it has become one of the containers forbidden "
            "above. Any wording inside one is set straight across the middle, never "
            "curved around a rim, and is a real word or nothing at all.\n"
        )
    else:
        common = (
            "- The background runs unbroken from edge to edge, behind everything. The only "
            "shapes laid over it are the ones section 3 names — the offer block, the loyalty "
            "badge, the footer band. There is no other panel, card, tile, window, inset, "
            "plate, frame, box or rounded container anywhere in this composition.\n"
        )
    references_note = (
        "- Read nothing off the attached references. Every word on them belongs to their "
        "campaign and their product: their origin lines, quality grades, weights, dates and "
        "prices. Copying a line like a country of origin or a quality class into this "
        "artwork puts a claim on this product that nobody made about it. The only words "
        "that appear here are the ones in section 5."
    )

    if slot is None:
        room = ""
        if offer_slot is not None:
            room = (
                f"- The product stands in {describe_product_room(offer_slot)}, and is the "
                "hero of the frame: give it the scale that deserves. The room is not a shape "
                "and is never drawn; it is simply where the product goes.\n"
                f"- The studio prints the offer block into {describe(offer_slot)} "
                "afterwards, in front of everything already there. The product may run down "
                "behind it and be partly covered by it — that is how this brand stages a "
                "pack — but what the block covers is lost. So the part a shopper identifies "
                "the product by, its brand name, its logo, its label artwork and its stated "
                f"size, sits above y {offer_slot.y:.0%} where the printing cannot reach it. "
                "Its base, its shadow and its reflection may go behind the block freely.\n"
            )
        return (
            "=== 6. THE GROUND IS CONTINUOUS, AND THE PRODUCT IS YOURS TO STAGE ===\n"
            + common
            + "- No packshot is being composited into this layout. The product in section 1c "
            "is yours to render, as part of the artwork, and the visual is finished when you "
            "have drawn it. Light it into the ground the way section 8 describes.\n"
            + room
            + "- Render the product as it really is. Its packaging, its proportions, its "
            "colours and the lettering printed on it are the thing being advertised, and a "
            "shopper has to recognise it on the shelf from this picture. Do not invent a "
            "pack, do not simplify one, and do not leave the printing off — an unbranded "
            "version of a branded product is a different product. Any lettering that does "
            "appear on the pack is in the campaign language, never English.\n"
            + _clear_for_the_block_line(offer_slot)
            + "- One unit unless the copy deck's offer is for more than one. A multi-buy may "
            "show the quantity it prices and no more: '2+1 gratis' is three, and a fourth "
            "pack in the picture contradicts the offer beside it.\n"
            "- The attached reference images are earlier campaigns for OTHER products. Take "
            "their construction, typography, palette and devices, as section 3 sets out — "
            "not their product, their crop or their light.\n"
            + references_note
        )

    # What the layout is told it has, and who it has it for.
    if offer_slot is not None:
        room = (
            f"- Lay this composition out in {describe_free_space(slot, offer_slot)}. That is "
            "the room the headline has. The offer block, the loyalty badge and the footer are "
            "printed onto this artwork afterwards and are not yours to place.\n"
        )
    else:
        room = (
            f"- Lay this composition out in {describe_free_space(slot)}. That is the room the "
            "headline, the offer block, the loyalty badge and the footer have, and they are "
            "sized to fit it — a block that has to spread outside it to fit is a block set "
            "too large.\n"
        )

    # The hero region is staged, and the pack is composited into it afterwards. Which means
    # the two rules below are about two different things and were being written as though they
    # were about one: what goes there is the FOOD and its props (`cat['staging']`), and what
    # must not go there is a second retail pack or any mark of the reservation itself.
    #
    # Said as "no change of tone or texture from the gradient around it, and nobody must be
    # able to tell any part of it was left alone" — which is what stood here, one line under
    # the instruction to stage a slate board and a garnish in it — the two cancel out, and the
    # reviewer's own section 1 now says the opposite as well ("hero cooked food staging in this
    # area is allowed and encouraged"). So the forbidden list is narrowed to the things that
    # actually give the reservation away.
    return (
        "=== 6. THE GROUND IS CONTINUOUS AND HERO STAGING IS PRESENT ===\n"
        + common
        + room
        + f"- In the central hero region — {describe(slot)} — stage the hero visual according to its category context ({cat['label']}): {cat['staging']}.\n"
        + f"- Keep the staged category elements ({cat['surface']}, {cat['props']}), and the upper-corner emblems where applicable.\n"
        + "- A real photograph of the product is composited into the middle of that region "
        "afterwards, so the retail pack itself is not yours to draw: no packet, bottle, bag, "
        "box, tray, punnet or labelled container stands in the middle of the hero region. The "
        "food, the board it is served on and the props around it are exactly what belongs "
        "there — they are what the pack will be standing among.\n"
        + "- Nothing marks the region out as reserved. No panel, card, band, plate, frame, "
        "rounded corner or outline around it; no tint, no lighter or darker patch, no vignette "
        "of its own, no step in tone or texture at its edge. It is lit as part of the scene "
        "(section 8) and its staging continues into the ground around it: someone looking at "
        "the finished artwork sees a staged hero shot, not a space that was held open.\n"
        + _clear_for_the_block_line(offer_slot)
        + references_note
    )


def _lit_region(slot) -> str:
    """What section 8's highlight is lifting."""
    if slot is None:
        return "the area the product stands in"
    return "the reserved rectangle described in section 6"


def _product_unknown(slot) -> str:
    """Section 1c when nothing has measured the packshot.

    Which is a different situation in each case. With a slot the layout is being rendered
    blind around a photograph nobody has described; with none, the product is the model's
    own to draw and the brief in section 4 is all it needs.
    """
    if slot is None:
        return "- (render the product named in section 4, as described in section 6)"
    return "- (not yet known)"


def _held_back_space_line(slot) -> str:
    """The section 5b rule keeping type out of the reserved space."""
    if slot is None:
        return (
            "- The product needs room of its own. If a block will not fit the space left "
            "around it, set the block smaller; never push it over the product and never "
            "push it into another block."
        )
    return (
        "- The space section 6 holds back carries nothing but background, and no role from "
        "this list is set inside it. If a block will not fit the room left around it, set "
        "the block smaller; never push it into that space and never push it into another "
        "block."
    )



# What the model is told to typeset, and what it is told to leave alone. The offer block is
# not in its hands any more: `services.offer_block` draws it afterwards from the same copy
# deck, so the artwork gets one arrangement of it rather than a fresh interpretation each
# render. What is left for the model is the part that is supposed to vary — the headline.
_COPY_RULES = """- Every string above is mandatory and appears exactly once. If the layout is tight, set the secondary lines smaller or tighten the leading — never drop a line, never merge two lines into one, never abbreviate.
- Write nothing else. No extra headline, no invented price, no filler text, no lorem ipsum, no repeated line, no signature, no caption.
- The copy is in {language}. Reproduce every diacritic: ă â î ș ț and their capitals Ă Â Î Ș Ț are different letters from a, i, s, t — PREȚ is not PRET, PROSPEȚIME is not PROSPETIME, aplicația is not aplicatia. A dropped diacritic is a misspelling.
- The comma below ș and ț belongs to that letter and touches it. It is never set as a separate mark, and never drifts onto a neighbouring word. Set no apostrophe, quote mark, tick or floating comma anywhere the deck does not have one — a stray mark between two words is the commonest way this artwork goes out misspelled."""


def _copy_sections(copy_deck, copy_block: str, language: str, offer_slot, slot) -> str:
    """Sections 5 and 5b: the words, and where they go.

    Two versions, because the offer block may or may not be the model's to draw. When it is
    typeset afterwards the model is given the headline and nothing else — listing the prices
    here and then covering them over would be paying for a render of type nobody will see,
    and inviting it to set a second copy of the offer somewhere the block does not reach.
    """
    from services.layout import describe

    if offer_slot is not None:
        return f"""=== 5. COPY DECK — typeset the headline, and nothing else ===
The only words you set are the headline lines below, character for character. The role name and the arrow are labels for you and are never drawn.
{copy_block or "    (no headline supplied)"}
{_COPY_RULES.format(language=language)}

=== 5b. WHERE THE TYPE GOES ===
- The headline: the display area, in the upper part of the canvas. Nothing else is set there.
{_benefit_strip_line(copy_deck)}
- The brand logo: the header, at the placement section 2 states.
- THE OFFER IS NOT YOURS TO SET. The price, the discount figure, the loyalty badge, the product name, the validity dates, the unit price, the legal line and the footer are printed onto this artwork afterwards, by the studio, from the approved copy deck. Do not draw them, do not sketch them, do not leave a label or a placeholder for them, and do not invent a price of your own anywhere in the frame.
- {describe(offer_slot)} is where that offer block will be printed. Draw no offer furniture there and none anywhere else: no panel, no card, no red shape, no rounded container, no tint, no outline, no price text.
- The brand's own provenance marks are a different matter and DO belong in the render. Section 7 says where they go and what they are."""

    return f"""=== 5. COPY DECK — typeset these strings and no others ===
Every word in the artwork comes from this list. Each line below names a role, then an arrow, then the text to set — and everything after the arrow is that text, character for character. The role name and the arrow are labels for you and are never drawn. Nothing is added around the text: no quotation marks, no guillemets, no brackets.
{copy_block or "    (no copy deck supplied)"}
{_COPY_RULES.format(language=language)}
- Small lettering inside badges and roundels must be real words from this deck or left out. Do not fill a small mark with letter-shaped texture.
- A circular seal sets its words straight across the middle. Leave its rim plain. Type curved around the edge of a small roundel comes back as letter-shaped noise every time.
- Each string already carries its own symbols. The discount figure includes its percent sign and the prices include their currency — set that sign in the brand's style, but do not add a second one alongside it.

=== 5b. WHERE EACH STRING GOES ===
Type lives in three places in this layout: the header (the logo and its clear space), the display area (the headline), and the offer block — the panel or band carrying the price.

- Headline lines: the display area, in the upper part of the canvas. Nothing else is set there.
- Product descriptor and Product qualifier line: inside the offer block, set next to or directly above the price lockup. They never sit under the headline as a subtitle and never float on their own in the middle of the canvas.
- Discount figure, price labels and values, Loyalty badge wording, Validity dates, Unit price, Legal price disclosure: all inside the offer block.
- Footer line: the footer band at the bottom of the canvas, outside the offer block.
{_held_back_space_line(slot)}

PRICE SETTING
- Each price value in section 5 carries a 'set as' line naming its three parts: the large integer, then one small two-line stack beside it holding the currency over the decimals. Build exactly that and nothing more.
- Do not rule a line through a price unless the brand's stated price rules call for one, and never let a rule cross the currency or the decimals.
- Set no digits that are not in section 5. Each label owns one figure.
- If section 5 carries no price, this artwork carries no price: no label, no figure, no currency, no empty lockup waiting to be filled, and no number of your own in its place. Inventing a price is the one error on this list that cannot be corrected after the artwork ships, because a shopper has already been told what something costs."""


#: Codes the copy deck and the brand DNA come back with, as the language's own name. The deck's
#: field is a two-letter code by default (`CopyDeckSchema.language` defaults to "RO"), and the
#: prompt was passing it straight through: "The copy is in RO", at the head of the paragraph
#: telling the model which alphabet's diacritics it must reproduce. Naming the language is the
#: whole point of that sentence.
_LANGUAGE_NAMES = {
    "ro": "Romanian",
    "ron": "Romanian",
    "rou": "Romanian",
    "en": "English",
    "eng": "English",
    "hu": "Hungarian",
    "fr": "French",
    "it": "Italian",
    "es": "Spanish",
    "pl": "Polish",
    "de": "German",
}


def _deck_language(copy_deck) -> str | None:
    """The deck's language, but only when the deck actually stated one.

    `CopyDeckSchema.language` defaults to "RO", so `deck.language` is never falsy — which made
    every arm after it in the fallback chain dead code. A brief written in Hungarian, whose
    extraction says so and whose deck came back without the field, reached the renderer as
    Romanian on the strength of a default nobody chose. Pydantic records which fields were
    supplied, so the default can be told apart from the answer.
    """
    if copy_deck is None:
        return None
    stated = getattr(copy_deck, "model_fields_set", None)
    if stated is not None and "language" not in stated:
        return None
    return getattr(copy_deck, "language", None)


def _language_name(*candidates: str | None) -> str:
    """The first language actually stated, by name."""
    for candidate in candidates:
        text = (candidate or "").strip()
        if not text:
            continue
        named = _LANGUAGE_NAMES.get(text.lower())
        if named:
            return named
        # Already a name, or a language this table does not know — either way the model reads
        # it better than it reads a code, so pass it through rather than defaulting over it.
        if len(text) > 3:
            return text
    return "Romanian"


def build_composition_prompt(
    extraction,
    brand_dna,
    provenance: dict,
    copy_deck,
    slot,
    concept=None,
    product_brief=None,
    offer_slot=None,
) -> str:
    """Assemble the stage-7a image prompt.

    Nothing here is campaign-specific: the brief supplies the facts, `brand_dna` the
    constants, `provenance` the structural technique taken from the matched references,
    `copy_deck` the exact strings to typeset.

    `slot` is the rectangle to leave empty for the packshot — or None when no packshot is
    going to be composited, in which case the product is the layout's own to render and
    section 6 asks for it outright rather than holding a space open for something that is
    not coming.

    `concept` carries the campaign idea so the layout serves something; `product_brief`
    describes the packshot that will be dropped into the empty region afterwards. Without
    that second one the scene is rendered blind — it cannot light a region for a product
    whose shape and tone it has never been told.

    `provenance` maps a technique element -> {"reference_id", "value"}, as produced by
    `services.matching.assign_elements`.
    """

    def line(label: str, value) -> str:
        return f"- {label}: {value}\n" if value else ""

    def copy_line(label: str, value) -> str:
        # No quote marks around the value. Delimiters get typeset: guillemets around each
        # string, however clearly they were labelled as delimiters, came back drawn into
        # the headline.
        return f"    {label} >> {value}\n" if value else ""

    aspect = _aspect_label(extraction.format)
    cat = match_category_context(extraction.products if extraction else None)

    language = _language_name(
        _deck_language(copy_deck),
        extraction.language,
        getattr(brand_dna, "language", None) if brand_dna else None,
        getattr(copy_deck, "language", None),
    )

    brief_block = (
        line("Objective", extraction.objective)
        + line("Offer mechanic", extraction.offer_mechanic)
        + line("Audience", extraction.audience)
        + line("Tone", extraction.tone)
        + line("Channel", extraction.channel)
        + line("Products", ", ".join(extraction.products or []))
        + line("Mandatory elements", "; ".join(extraction.mandatory_elements or []))
    )

    # The offer block's own description is withheld from both of the blocks below when the
    # studio is printing it. See `services.offer_block.TECHNIQUE_ELEMENTS`.
    from services import offer_block

    studio_sets_offer = offer_slot is not None

    dna_block = ""
    if brand_dna:
        dna_block = (
            line("Palette", brand_dna.palette)
            + line("Background system", getattr(brand_dna, "background_system", None))
            + line("Logo lockups", getattr(brand_dna, "logo_lockups", None))
            + line("Logo usage", brand_dna.logo_usage)
            + line("Clear space and margins", brand_dna.clear_space)
            + line("Type system", brand_dna.type_system)
            + line("Headline system", getattr(brand_dna, "headline_system", None))
            + (line("Price lockup rules", getattr(brand_dna, "price_lockup_rules", None)) if offer_slot is None else "")
            + (line("Loyalty badge", getattr(brand_dna, "loyalty_badge", None)) if offer_slot is None else "")
            + line("Recurring visual devices", brand_dna.recurring_visual_devices)
        )

    technique_block = ""
    if provenance:
        for element, data in provenance.items():
            if studio_sets_offer and element in offer_block.TECHNIQUE_ELEMENTS:
                continue
            ref_id = data.get("reference_id", "default")
            val = data.get("value", "")
            technique_block += line(f"{element} (from ref {ref_id})", val)

    copy_block = ""
    if copy_deck:
        for index, headline_line in enumerate(copy_deck.headline_lines or [], start=1):
            copy_block += copy_line(f"Headline line {index}", headline_line)
        copy_block += describe_headline_emphasis(copy_deck)
        for index, benefit in enumerate(copy_deck.benefit_lines or [], start=1):
            copy_block += copy_line(f"Benefit strip item {index}", benefit)
    # Everything below the headline is the offer block's, and the offer block is typeset
    # afterwards when `offer_slot` says so. Listing those strings here would pay for a
    # render of type that is about to be covered over.
    if copy_deck and offer_slot is None:
            copy_block += copy_line("Product descriptor", copy_deck.product_descriptor)
            copy_block += copy_line("Product qualifier line", copy_deck.product_qualifier)
            copy_block += describe_discount_figure(copy_deck.discount_figure)
            # A label is only listed when its figure is. Listing "Full price label >> PREȚ
            # ÎNTREG" with no value beneath it asks for a price lockup and supplies no price,
            # and the model fills the gap: a brief whose deck correctly wrote no price came back
            # as finished artwork reading 39,90 LEI — a figure nobody in the chain ever stated.
            if copy_deck.price_full_value:
                copy_block += copy_line("Full price label", copy_deck.price_full_label)
                copy_block += describe_price_lockup("Full price value", copy_deck.price_full_value)
            if copy_deck.price_member_value:
                copy_block += copy_line("Member price label", copy_deck.price_member_label)
                copy_block += describe_price_lockup("Member price value", copy_deck.price_member_value)
            copy_block += copy_line("Loyalty badge wording", copy_deck.loyalty_badge_text)
            copy_block += copy_line("Validity dates", copy_deck.validity_line)
            copy_block += copy_line("Legal price disclosure", copy_deck.legal_line)
            copy_block += copy_line("Unit price", copy_deck.unit_price_line)
            copy_block += copy_line("Footer line", copy_deck.footer_line)

    concept_block = ""
    if concept:
        concept_block = (
            line("Occasion", concept.occasion)
            + line("Shopper insight", concept.insight)
            + line("Hook", concept.hook)
            + line("Staging the product needs", concept.art_direction)
        )

    return f"""You are a senior art director producing finished retail campaign artwork for print-ready release. Render one complete advertising visual.

=== 1. CANVAS ===
- Aspect ratio: {aspect}. Build the layout for this ratio; do not letterbox or pad.
- Finished artwork quality: vector-sharp type, clean edges, no mockup framing, no device frame, no watermark, no border.

=== 1b. THE IDEA THIS VISUAL IS ABOUT ===
{concept_block or "- (no concept on file — follow the brief and the brand's technique)"}
- The layout serves the idea: what the eye reaches first, how much room the product gets, where the light falls. A correct arrangement of the required elements that says nothing is a failed layout.

=== 1c. THE PRODUCT THIS LAYOUT IS FOR ===
{product_brief or _product_unknown(slot)}

=== 2. BRAND CONSTANTS — reproduce with full fidelity ===
{dna_block or "- (no brand DNA on file)"}

=== 3. STRUCTURAL TECHNIQUE — how this brand builds this kind of asset ===
{technique_block or "- (no matched references; follow the brand constants alone)"}

{_copied_and_original(offer_slot)}

=== 4. CAMPAIGN ===
{brief_block or "- (no structured brief fields)"}

{_copy_sections(copy_deck, copy_block, language, offer_slot, slot)}

{_ground_block(slot, offer_slot, cat_context=cat)}

=== 7. ART DIRECTION ===
- Every text block must sit fully inside the frame with its own clear space; nothing clipped by an edge, nothing overlapping another block.
{_keep_clear_line(slot, offer_slot)}
- Typography: correct optical kerning, consistent baselines, no stretched or condensed-by-scaling letterforms, no faux italic.
- The headline is set, not poured in. Break the lines where the sense breaks, size them so one phrase leads, and leave the block room to breathe. Three cramped lines reaching for both margins is a failed setting even when the words are right.
- The headline block is bounded like any other element: it sits inside the top 33% of the canvas, and inside the middle 88% of its width, leaving at least 6% of the frame width clear on the left and on the right. No letter, accent or descender crosses those lines, and none of it enters the logo's clear space. Size the type to fit that box — a headline is made to fit its space, the space is not surrendered to the headline.
{_emphasis_direction(copy_deck)}- Upper-corner emblems: the brand's provenance marks, in fine gold line art — a double-circle gold WAU medallion in the top-left corner, and {cat['emblem']} in the top-right. Set both small, clear of the headline's own space and clear of the logo's, and give neither a price, a percentage or a date. Said here rather than in section 5b because it holds whoever is setting the offer block.
- Staging and Composition ({cat['label']}): {cat['staging']}. Surface: {cat['surface']}. Prop elements: {cat['props']}.
- Two different finishes in one frame, and the line between them is what makes this artwork rather than a photograph of a poster. The hero staging — the food, the board, the props — is photographic: real texture, real specular highlights, shallow depth of field, studio light. Everything laid over it is not: the type, the logo and the emblems are vector-sharp and flat, set on a graded gradient ground. No mockup framing, no paper texture, no photograph of a printed page.

=== 8. THE BACKGROUND — built for this campaign ===
- The ground follows the brand's background system stated in section 2: its colours, its gradient type, its corner treatment. That part is fixed.
- Everything else about it is an original composition for this visual, not a copy of the reference's ground. Place the light where it serves THIS product and THIS layout: the highlight sits where the eye should enter, falls off towards the corners with a subtle dark vignette, and lifts {_lit_region(slot)} enough that the product reads against it. Light it by grading the gradient itself with warm atmospheric studio spotlighting, never by laying a lighter shape over it.
- Contact shadow and grounding: Every physical object resting on the surface ({cat['surface']}) — including props and product — must cast a crisp, dark contact shadow directly beneath its bottom edge where it meets the ground, ensuring all elements are firmly anchored and never appear floating.
- Judge it as a finished piece of art direction. A flat fill with the product dropped in the middle is the default this must beat: give the ground depth, a considered light direction, and a tonal range that separates the headline, the product and the offer panel into three clear planes.
- No stock-photo scenery, no tables, blankets, kitchens, markets or outdoor locations unless the brand's background system explicitly calls for them. No pattern library motifs, no confetti, no generic swooshes, no lens flares, no bokeh circles, no drop-shadowed clip art."""


def _aspect_label(format_hint: str | None) -> str:
    from services.gemini_image import aspect_for

    return aspect_for(format_hint)


SCENE_QUALITY_CHECK_SYSTEM_PROMPT = """You are a pre-flight reviewer checking a generated campaign layout BEFORE the product photograph is composited into it.

The reserved rectangle stated in the request is where a real product photograph will be pasted. Judge the artwork against these criteria and nothing else.

1. RESERVED AREA
   - The stated rectangle is where a product packshot will be composited. Hero cooked food staging on a rustic slate slab is allowed and encouraged in this area. Only report a failure if a duplicate retail packaged box or plastic tray product is drawn directly inside it.
   - Set `reserved_area_occupied` true ONLY when a duplicate retail product package or box occupies the exact packshot spot. Leave it false when food staging or continuous background is present.

Report every finding in `issues`. Findings from sections 2 and 3 go in `copy_defects` as
well as in `issues` — those two sections are about the words and figures on the artwork,
which are the one thing the layout is not free to get wrong, so they are counted separately
from everything else.

2. COPY FIDELITY (critical)
   - Compare every visible string against the supplied copy deck. Report each string that is misspelled, has a missing or wrong diacritic, is paraphrased, is truncated, is duplicated, or does not appear in the deck at all.
   - A string that runs off the edge of the frame, or that disappears behind another element, is truncated. Read what is actually legible and compare that against the deck: a headline set as PENTRU TOATĂ CAS when the deck says PENTRU TOATĂ CASA is a missing word, not a tight margin, and it belongs here and not in the layout section. Check the last line of every multi-line block — that is where the overrun lands.
   - Report any text in the artwork that is not in the copy deck, including invented prices, dates, disclaimers, captions and signatures.
   - Report any string from the deck that is missing from the artwork.
   - Report any garbled, smeared or nonsensical lettering.
   - Report a stray apostrophe, quote mark, tick or floating comma between or after words where the deck has none — including a comma-below from ș or ț that has drifted off its letter.
   - Read the small lettering inside every badge, roundel and seal. Report lettering there that is not a string from the deck, a word set more than once around the same mark, and any text curved around a roundel's rim.
   - Report a price whose label cannot be told apart from the other price's: two labels stacked against one figure, or one figure serving both labels.
   - Report a percent sign, superscript or other symbol set on the discount figure that is not in the deck's own string for it.

3. THE PRICE LOCKUP (critical)
   - The request states how each price is to be set, part by part. Judge it against that statement and not against a house style of your own: if the request says the currency and the decimals are stacked small beside a large integer, that arrangement is correct and is not to be reported.
   - Report anything in the lockup beyond the parts the request names: a third line in the stack, a year, a date, a shelf code, a repeated decimal group, or any digit that is not in the copy deck.
   - Report decimals detached from their own whole number, a stack sitting against the wrong price, or a price whose parts are so far apart they do not read as one figure.
   - Report a strike-through, rule, box or badge laid over a price when the brand's stated price rules do not call for one, and report one that crosses the currency, the decimals, the label, or any part of the other price.
   - Report a price label with no figure of its own, and any price at all when the copy deck carries none.
   - Read the two prices as a shopper would. Report a members' or loyalty price that is not lower than the full price set above it — a lockup that asks more from the cardholder than from everyone else is wrong however cleanly it is set.

4. LAYOUT
   - Report text clipped by the frame edge, text overlapping other text, and text overlapping the reserved rectangle.
   - Report crowding: blocks with no clear space between them, and a headline whose letters or accents reach past the middle 88% of the frame width, drop below the top third, or enter the logo's clear space.
   - Report any comparison with another product, category, brand or retailer in the visible copy — 'mai ieftin ca', 'cheaper than', 'better than'. Only the product's own former price may be set against the new one.
   - Every string belonging to the offer block — product descriptor, qualifier, discount figure, price labels and values, loyalty badge wording, validity dates, unit price, legal disclosure — must sit inside that block. Report any of them left floating on the background outside it.

5. BRAND CONSTANTS
   - Report a logo that is distorted, wrongly coloured, wrongly placed or missing.
   - Report colours outside the stated brand palette.

Set `passed` to false if any criterion in group 1, 2 or 3 fails, or if group 4 or 5 has a defect a brand manager would send back. Put each defect in `issues` as one concrete sentence naming what and where. In `improvement_feedback`, write the specific instruction that would fix them on a re-render — quote the exact correct string when copy is wrong. Score 1-10."""


VISUAL_QUALITY_CHECK_SYSTEM_PROMPT = """You are a pre-flight reviewer checking finished retail campaign artwork with a real product photograph composited into it.

You are judging technical consistency across the following 7 core criteria:

1. PRODUCT CUT-OUT QUALITY (`cutout_quality_score`, 1-10)
   - Inspect edges around the product cut-out. Report any rectangular edge, tone step, colour box, halo, fringing, or hard seam around the product, and any place where the background gradient breaks or is discontinuous.

2. LIGHTING CONSISTENCY (`lighting_consistency_score`, 1-10)
   - Verify that the product and background share the same lighting direction, color temperature, and specular highlight positions. Report lighting mismatches.

3. SHADOW REALISM (`shadow_realism_score`, 1-10)
   - Report the product floating: it needs a soft, realistic contact shadow under it anchoring it to the surface plane implied by the layout. Report shadows with unnatural direction, shape, or hardness.

4. PERSPECTIVE CONSISTENCY (`perspective_consistency_score`, 1-10)
   - Verify that all elements (product, background elements, offer block, and floor plane) share a believable, coherent viewpoint and camera angle.

5. PACKAGING FIDELITY (`packaging_fidelity_score`, 1-10)
   - Verify that the packaging matches the real product photograph accurately without missing parts, strange AI distortions, or clipped label art. Report if more than one product appears or if unwanted extraneous packaging is present.

6. TEXT ACCURACY (`text_accuracy_score`, 1-10)
   - Ensure all typography is clean and accurate. Report hallucinated text, garbled letters, spelling errors, or unapproved copy additions.

7. BRAND COMPLIANCE (`brand_compliance_score`, 1-10)
   - Verify correct logo placement, brand color palette adherence, official typography, and mandatory promotional badges. Report product overlapping headlines, offer panels, badges, or logos.

Set `passed` to false if any criterion drops below 7/10 or has a defect a brand manager would reject. Put each defect in `issues` as one concrete sentence naming what and where. In `improvement_feedback`, write the specific instruction that would fix it on a re-render. Score overall 1-10."""
