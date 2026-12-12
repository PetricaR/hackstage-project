# 04 · Detergent Ariel — mecanică 2+1 gratis

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 4:5 — 960×1200, feed mobil |
| Channel | Social — feed |
| Language | RO |
| Mechanic | 2+1 gratis — fără procent |
| Packshot | Feed promoții → web |

## Brief

```text
Detergent lichid Ariel Mountain Spring, 1,1 L, 20 spălări.
Ofertă 2+1 gratis cu card Act For Good: cumperi două, primești a treia gratuit.
Preț bucată 34,99 lei; la 2+1, cele trei sticle costă 69,98 lei, adică 23,33 lei bucata.
Valabil 22 iulie – 4 august 2026. Ofertă în limita stocului disponibil.

Post 4:5 pentru feed mobil, audiență gospodării cu 2+ persoane, ton practic și
direct. Mecanica e mesajul: „2+1 GRATIS" trebuie să fie primul lucru citit,
înaintea prețului. CTA „Doar în Carrefour".
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate,
mențiunea privind stocul, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `offer_mechanic` | 2+1 gratis cu Act For Good, 34,99 lei/buc → 23,33 lei/buc, 22 iulie – 4 august 2026 |
| `products` | `["Detergent lichid Ariel Mountain Spring, 1,1 L"]` |
| `audience` | Households of 2+ |
| `tone` | Practical, direct |
| `format` / `channel` | `4:5` / Social |
| `mandatory_elements` | Logo, AFG badge, validity, stock disclaimer, footer |
| `open_questions` | — |

## Copy deck

Lockup-ul dual de preț nu se aplică — nu există un „preț întreg" și un „preț cu card" pentru
același articol, ci un preț pe bucată și un preț efectiv la pachet.

| Câmp | Valoare |
| --- | --- |
| `loyalty_badge_text` | `2+1 GRATIS` |
| `discount_figure` | `null` — mecanica nu e un procent |
| `price_full_label` / `price_full_value` | `PREȚ BUCATĂ` / `34,99 LEI` |
| `price_member_label` / `price_member_value` | `LA 2+1` / `23,33 LEI` |
| `legal_line` | `null` — nu se face reclamă la un preț de referință |
| `unit_price_line` | `31,81 lei/l` (34,99 ÷ 1,1) |

## Ce testează

**O mecanică ce nu e o reducere procentuală.** Referințele Carrefour sunt toate construite pe
lockup dual + procent, iar un model care extrage tehnica de acolo și o aplică orbește
inventează un „−33%" care nu e greșit matematic și e greșit legal: 2+1 nu se comunică ca
reducere de preț, iar disclosure-ul OUG 34/2022 nu se aplică pentru că nu se face reclamă la
un preț de referință. `legal_line` trebuie să rămână `null`.

**Un element obligatoriu care nu are câmp propriu.** „În limita stocului disponibil" nu e
niciun câmp din `CopyDeckSchema` — intră în `mandatory_elements` la extracție și trebuie să
ajungă în zona de subsol. Cazul în care schema copy deck-ului e mai îngustă decât brieful, și
merită urmărit unde aterizează textul.
