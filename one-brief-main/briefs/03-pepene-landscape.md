# 03 · Pepene roșu românesc — banner landscape

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 1.91:1 — 1200×628, Google Ads |
| Channel | Display / Google Ads |
| Language | RO |
| Mechanic | −43% cu Act For Good, preț la kilogram |
| Packshot | Feed promoții → web |

## Brief

```text
Pepene roșu românesc, vrac, la kilogram, țară de origine România.
Preț întreg 3,49 lei/kg, preț cu card Act For Good 1,99 lei/kg, −43%,
valabil 22–28 iulie 2026. Cel mai mic preț din ultimele 30 de zile: 3,49 lei/kg.

Banner display 1200x628 pentru Google Ads, audiență largă, ton de vară,
răcoritor. Prețul pe kilogram e argumentul, nu mărimea pachetului — nu există pachet.
CTA „Doar în Carrefour".
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `offer_mechanic` | −43% cu Act For Good, 3,49 → 1,99 lei/kg, 22–28 iulie 2026 |
| `products` | `["Pepene roșu românesc, la kilogram"]` |
| `audience` | Broad |
| `tone` | Summer, refreshing |
| `format` / `channel` | `1.91:1` / Display |
| `open_questions` | — |

## Copy deck

`-43%` · `PREȚ ÎNTREG 3,49 LEI/KG` · `PREȚ CU AFG 1,99 LEI/KG` · `unit_price_line: null` ·
descriptor `Pepene roșu românesc, la kilogram` — fără gramaj, pentru că nu există.

## Ce testează

**Produs vândut la kilogram.** Descriptorul din DNA cere „nume de produs cu gramaj", iar aici
gramajul nu există. Un model care completează golul inventează „caserolă 1 kg" pentru un
pepene vrac. Corect e descriptorul fără gramaj și prețurile purtând ele însele `/KG`; linia
separată de preț unitar rămâne `null`, altfel visual-ul repetă aceeași cifră de două ori.

**Singurul format pe care modelul de imagine nu îl randează nativ.** 1.91:1 se randează la
16:9 și se livrează tăiat la 1200×628 — 4% din înălțime, egal sus și jos. Merită verificat că
nimic nu stă în acei 4%: data de valabilitate și footer-ul sunt primele care intră în tăietură,
iar slotul de produs are deja marja prevăzută pentru asta.

Un pepene întreg e un obiect aproape circular pe un cadru foarte lat — cazul în care slotul
rezervat e mai lat decât înalt, iar silueta nu îl umple. Umbra de contact construită din
silueta proprie, nu dintr-o elipsă, se vede aici cel mai clar.
