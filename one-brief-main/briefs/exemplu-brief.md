# Exemplu de brief — One-Brief

A worked example of what a marketer pastes into the brief box, and what the pipeline makes
of it. The app takes exactly one input — free text, `Brief.raw_text` — so everything below
that isn't the brief itself is there to show what that text turns into.

Brand: **Carrefour Romania** (seeded by `backend/seed_carrefour.py`).

---

## 1. The brief, as pasted

This is the whole input. Copy the block, nothing else.

```text
Coacăze roșii, caserolă 125 g, țară de origine România, calitatea I.
Promoție Act For Good: preț întreg 9,99 lei, preț cu card AFG 5,59 lei, −44%,
valabil 22–28 iulie 2026. Cel mai mic preț din ultimele 30 de zile: 9,99 lei.
Preț unitar 44,72 lei/kg.

Post social 1:1 pentru familii cu copii, ton proaspăt de sezon, accent pe
prospețime și pe fructele de vară. CTA „Doar în Carrefour".
Obligatoriu: logo Carrefour, badge Act For Good, intervalul de valabilitate,
footer-ul cu aplicația. Limba: română, cu diacritice.
```

### Why it is written this way

Every number that will appear on the artwork is stated in the brief. Stage 6b writes the
copy deck strictly from the brief, and a field the brief doesn't supply stays `null` rather
than being invented — so an unstated unit price is a missing line on the visual, not a
guessed one. The four things worth being explicit about:

| In the brief | Why it matters |
| --- | --- |
| Both prices, as digits | The dual price lockup (full above, member below) is a Carrefour device. One price renders half a lockup. |
| The 30-day reference price | OUG 34/2022 disclosure. No reference price in the brief → `legal_line: null` → the line is absent. |
| The validity range | Otherwise the date band is empty, and the promo reads as open-ended. |
| The format, by name or placement | "Post social 1:1", "display în magazin", "story" all resolve in `services/formats.py`. Unstated, it falls back to 1:1. |

Format aliases are matched in Romanian and English and accept placements, not just ratios —
`1:1`, `pătrat`, `post social`, `story`, `in-store`, `banner`, `catalog` all land on a spec.

---

## 2. What stage 3 extracts

`BriefExtraction`, after refinement (stage 2) and structured extraction (stage 3):

```json
{
  "objective": "Drive footfall and basket for the Act For Good summer fruit promotion",
  "offer_mechanic": "−44% with the Act For Good loyalty card, 9,99 lei → 5,59 lei, 22–28 July 2026",
  "products": ["Coacăze roșii, caserolă 125 g"],
  "audience": "Families with children",
  "tone": "Fresh, seasonal, warm",
  "mandatory_elements": [
    "Carrefour logo",
    "Act For Good badge",
    "Validity date range",
    "App footer"
  ],
  "format": "1:1",
  "channel": "Social",
  "cta": "Doar în Carrefour",
  "language": "RO",
  "open_questions": []
}
```

`open_questions` is empty because the brief determines every field. That is the point of
writing it this way — an undetermined field is never guessed, it is returned as `null` and
raised as a question, and the workspace shows it in amber as *not determined* until answered.

---

## 3. What stage 6b writes onto the visual

The copy deck, decided before a pixel is rendered. Stage 7 typesets these strings and is not
asked to write any of its own.

```json
{
  "headline_lines": ["VARA ARE", "GUST DE", "COACĂZE"],
  "product_descriptor": "Coacăze roșii, caserolă 125 g",
  "product_qualifier": "țară de origine România, calitatea I",
  "discount_figure": "-44%",
  "price_full_label": "PREȚ ÎNTREG",
  "price_full_value": "9,99 LEI",
  "price_member_label": "PREȚ CU AFG",
  "price_member_value": "5,59 LEI",
  "loyalty_badge_text": "PREȚ REDUS CU",
  "validity_line": "22 iulie – 28 iulie 2026",
  "legal_line": "Cel mai mic preț din ultimele 30 de zile: 9,99 lei",
  "unit_price_line": "44,72 lei/kg",
  "footer_line": "Descoperă toate ofertele din aplicația Carrefour",
  "language": "RO"
}
```

Every figure here traces back to a figure in the brief. The deck is stored as a JSON field on
the generated visual, so the numbers can be checked against the brief without reading them
back off the artwork.

---

## 4. Variants worth trying

Same product, different placements and different amounts of detail.

### In-store screen, 16:9

```text
Cartofi noi românești, sac 5 kg, −21% cu Act For Good, preț întreg 24,99 lei,
preț cu AFG 19,74 lei, 22–28 iulie 2026. Cel mai mic preț din ultimele 30 de zile:
24,99 lei. Display digital în magazin, format 16:9, accent pe origine locală și pe preț.
```

### Story, 9:16, premium tone

```text
Ceafă de porc iberic fără os feliată Wau, 100 g, 9,25 lei → 7,99 lei cu Act For Good,
valabil 22–28 iulie 2026. Story 9:16, ton premium, CTA „Descoperă în magazin".
```

### A rough note — what refinement is for

```text
we need a socail post for the nutella promo next week, 30% off, target families,
shop now, fun energetic feel
```

Stage 2 fixes the clarity, never the scope: the typo goes, "next week" stays vague, and the
missing prices come back as open questions rather than as numbers. Run this one to see the
amber *not determined* state — it is the honest output for a brief this thin, and the
contrast with the brief in section 1 is the whole argument for writing them properly.

---

## 5. Checklist before submitting

- [ ] Product named the way it appears on the shelf label, with pack size — the packshot
      lookup scores on how much of that name a feed row covers, and a near-miss is rejected
      rather than composited.
- [ ] Both prices, as digits, with the currency.
- [ ] Discount figure, if the creative should carry a badge.
- [ ] Lowest price in the last 30 days, if a reference price is being advertised.
- [ ] Validity range, with the year.
- [ ] Unit price, where the category requires one.
- [ ] Format or placement.
- [ ] Audience and tone.
- [ ] CTA, in the campaign language.
- [ ] Mandatory elements — logo, loyalty badge, footer, anything legal.
- [ ] Language, and whether diacritics are required.

Anything left off this list is not a defect in the brief — the pipeline handles a partial
brief by asking. It is only a defect if you expected the field to appear on the artwork.
