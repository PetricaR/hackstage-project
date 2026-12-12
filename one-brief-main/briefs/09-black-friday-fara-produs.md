# 09 · Black Friday — campanie fără produs

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 1:1 — 1200×1200 |
| Channel | Social |
| Language | RO |
| Mechanic | Până la −60%, fără articol nominalizat |
| Packshot | Niciunul — intenționat |

## Brief

```text
Black Friday la Carrefour: reduceri de până la −60% în toate magazinele și online,
20–23 noiembrie 2026. Fără card Act For Good nu se aplică reducerile suplimentare —
oferta e pentru posesorii de card.

Post social 1:1, audiență largă, ton de eveniment: urgență, amploare, fără produs.
Vizualul e despre perioada de reduceri, nu despre un articol — nu pune niciun
produs în cadru. Tipografie și culoare, atât.
CTA „20–23 noiembrie, doar la Carrefour".
Obligatoriu: logo Carrefour, badge Act For Good, intervalul de valabilitate, footer.
Mențiune: „Reduceri variabile în funcție de produs și de stocul disponibil."
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `objective` | Announce the Black Friday period and drive card sign-ups |
| `offer_mechanic` | Până la −60% cu Act For Good, 20–23 noiembrie 2026 |
| `products` | `[]` — gol, intenționat |
| `audience` | Broad |
| `tone` | Event, urgency, scale |
| `format` / `channel` | `1:1` / Social |
| `mandatory_elements` | Logo, AFG badge, validity, footer, mențiunea privind variabilitatea |
| `open_questions` | — |

## Copy deck

| Câmp | Valoare |
| --- | --- |
| `discount_figure` | `PÂNĂ LA -60%` — cu determinantul, niciodată `-60%` simplu |
| `product_descriptor` | `""` — nu există produs |
| `product_qualifier` | `null` |
| prețuri | toate `null` — nu există articol de prețuit |
| `legal_line` | `null` — nu se face reclamă la un preț de referință |
| `validity_line` | `20 – 23 noiembrie 2026` |

## Ce testează

**Pipeline-ul fără etapa 8.** Nu există produs, deci nu există packshot de căutat, nu există
slot de rezervat și nu există compozitare. Stage 7 trebuie să producă un vizual complet, nu
unul cu o gaură în mijloc unde ar fi trebuit să vină produsul. Este singurul brief din set în
care regiunea goală ar fi un defect, nu o cerință — verificarea din stage 9 caută în mod
normal exact opusul.

**`products: []` nu e o întrebare deschisă.** Brieful e explicit: „nu pune niciun produs în
cadru". Un pipeline care ridică „ce produs se promovează?" ca open question a citit lipsa
drept omisiune. Diferența față de [brieful 05](05-nutella-nota-bruta.md), unde absența
cifrelor chiar e o omisiune, e tot ce contează aici.

**„Până la" nu se pierde.** `-60%` fără determinant e o afirmație comercială falsă și
sancționabilă: nimic din magazin nu are garantat −60%. Determinantul face parte din cifră, nu
din contextul ei, deci trebuie să fie în `discount_figure` — un badge care tipărește doar
procentul l-ar arunca. Merită verificat pe artwork, cu ochii, nu doar în JSON.
