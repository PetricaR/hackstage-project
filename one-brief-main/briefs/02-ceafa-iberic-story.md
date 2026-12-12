# 02 · Ceafă de porc iberic Wau — story premium

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 9:16 — 1080×1920, story |
| Channel | Social — Stories / Reels |
| Language | RO |
| Mechanic | Reducere de preț cu AFG, fără badge de procent |
| Packshot | Feed promoții → web (nu e în bază) |

## Brief

```text
Ceafă de porc iberic fără os feliată Wau, 100 g, produs în Spania.
Preț întreg 9,25 lei, preț cu card Act For Good 7,99 lei, valabil 22–28 iulie 2026.
Cel mai mic preț din ultimele 30 de zile: 9,25 lei. Preț unitar 79,90 lei/kg.

Story 9:16 pentru adulți 30–50 care gătesc în weekend, ton premium și sobru —
fără exclamații, fără galben pe toată suprafața. Produsul e eroul, prețul e
discret dar lizibil. CTA „Descoperă în magazin".
Fără badge de procent: reducerea e mică și un badge mare ar ieftini produsul.
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `objective` | Trade shoppers up within the deli category |
| `offer_mechanic` | 9,25 → 7,99 lei cu Act For Good, 22–28 iulie 2026 |
| `products` | `["Ceafă de porc iberic fără os feliată Wau, 100 g"]` |
| `audience` | Adults 30–50 who cook at the weekend |
| `tone` | Premium, restrained |
| `format` / `channel` | `9:16` / Social |
| `mandatory_elements` | Logo, AFG badge, validity, footer |
| `open_questions` | — |

## Copy deck

`discount_figure: null` — cerut explicit în brief. Restul lockup-ului rămâne:
`PREȚ ÎNTREG 9,25 LEI` · `PREȚ CU AFG 7,99 LEI` · `79,90 lei/kg` · `22 iulie – 28 iulie 2026` ·
`Cel mai mic preț din ultimele 30 de zile: 9,25 lei` · qualifier `produs în Spania`.

## Ce testează

Două lucruri care se bat cap în cap cu ADN-ul mărcii, și trebuie să câștige brieful:

1. **Badge suprimat.** DNA-ul Carrefour are badge-ul de loialitate ca dispozitiv recurent, iar
   referințele îl poartă toate. Un brief care spune „fără badge de procent" trebuie respectat —
   `discount_figure` rămâne `null` și stage 7 nu are ce tipări. Dacă badge-ul apare totuși în
   randare, e o scurgere din referințe în copy, exact ce separă stage 6b de stage 7.
2. **Ton contra paletă.** „Premium și sobru" într-o marcă al cărei sistem de fundal e albastru
   și galben de mare intensitate. Constantele de brand nu se negociază; ce se schimbă e
   distribuția rolurilor de culoare — galbenul redus la accent, nu eliminat.

Produsul nu are packshot în bază, deci se declanșează cascada din
[packshot_sourcing.py](../app/backend/services/packshot_sourcing.py). Numele lung e util:
scorul de potrivire pe feed e proporția din numele produsului acoperită de rândul din feed, iar
„Ceafă de porc dezosată marinată" pică sub prag în loc să compoziteze un produs greșit la
fidelitate fotografică.
