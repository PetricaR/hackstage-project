# 01 · Cartofi noi românești — display in-store

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 16:9 — 1920×1080, in-store screen |
| Channel | In-store digital display |
| Language | RO |
| Mechanic | −21% cu Act For Good |
| Packshot | Seeded — `Cartofi noi românești 5kg` |

## Brief

```text
Cartofi noi românești, sac 5 kg, țară de origine România, calitatea I.
Promoție Act For Good: preț întreg 24,99 lei, preț cu card AFG 19,74 lei, −21%,
valabil 22–28 iulie 2026. Cel mai mic preț din ultimele 30 de zile: 24,99 lei.
Preț unitar 3,95 lei/kg.

Display digital în magazin, format 16:9, pentru clienți care fac cumpărăturile
săptămânale. Ton practic, accent pe origine locală și pe preț — se citește de la
patru metri, deci prețul și originea sunt singurele lucruri care contează.
CTA „Doar în Carrefour".
Obligatoriu: logo Carrefour, badge Act For Good, intervalul de valabilitate, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `objective` | Volume on a staple category during the local new-potato season |
| `offer_mechanic` | −21% cu Act For Good, 24,99 → 19,74 lei, 22–28 iulie 2026 |
| `products` | `["Cartofi noi românești, sac 5 kg"]` |
| `audience` | Weekly grocery shoppers |
| `tone` | Practical, local |
| `format` / `channel` | `16:9` / In-store |
| `cta` | Doar în Carrefour |
| `open_questions` | — |

## Copy deck

`-21%` · `PREȚ ÎNTREG 24,99 LEI` · `PREȚ CU AFG 19,74 LEI` · `3,95 lei/kg` ·
`22 iulie – 28 iulie 2026` · `Cel mai mic preț din ultimele 30 de zile: 24,99 lei` ·
descriptor `Cartofi noi românești, sac 5 kg` + qualifier `țară de origine România, calitatea I`

## Ce testează

Formatul cel mai lat pe care îl livrăm, cu un packshot deja în bază: `"display digital în
magazin"` se rezolvă la 16:9 prin aliasul `in-store` din [formats.py](../app/backend/services/formats.py),
înaintea aliasului generic `display`. Un sac de 5 kg e un obiect înalt — merită urmărit cum
se comportă slotul de produs rezervat de [layout.py](../app/backend/services/layout.py) într-un
cadru 1,78:1, unde înălțimea e resursa rară.

Distanța de citire dictată în brief („de la patru metri") ajunge în direcția de artă a stage
6a, nu în copy: e o instrucțiune despre ierarhie, nu un text care se tipărește.
