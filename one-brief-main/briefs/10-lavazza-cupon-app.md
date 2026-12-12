# 10 · Cafea Lavazza — cupon exclusiv în aplicație

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 4:5 — 960×1200, feed mobil |
| Channel | Social — feed, trafic către aplicație |
| Language | RO |
| Mechanic | −30% cu cupon digital, doar în aplicație |
| Packshot | Feed promoții → web |

## Brief

```text
Cafea boabe Lavazza Qualità Oro, 1 kg, 100% arabica, prăjire medie.
Preț întreg 89,99 lei, preț cu cupon 62,99 lei, −30%.
Cuponul se activează în aplicația Carrefour și se scanează la casă;
valabil 27 iulie – 2 august 2026, o singură utilizare per card Act For Good.
Cel mai mic preț din ultimele 30 de zile: 89,99 lei. Preț unitar 62,99 lei/kg.

Post 4:5 pentru feed mobil, băutori de cafea 28–55, ton cald, senzorial, dimineață.
Obiectivul real e descărcarea aplicației, nu vânzarea de cafea — cuponul e motivul
de a instala. Mecanica „activează cuponul în aplicație" trebuie să fie la fel de
vizibilă ca prețul. CTA „Activează cuponul în aplicație".
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate,
mențiunea „o singură utilizare per card", footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `objective` | App installs and activations, with the coupon as the reason to install |
| `offer_mechanic` | −30% cu cupon digital activat în aplicație, 89,99 → 62,99 lei, 27 iulie – 2 august 2026, o utilizare per card |
| `products` | `["Cafea boabe Lavazza Qualità Oro, 1 kg"]` |
| `audience` | Coffee drinkers, 28–55 |
| `tone` | Warm, sensory, morning |
| `format` / `channel` | `4:5` / Social |
| `cta` | Activează cuponul în aplicație |
| `open_questions` | — |

## Copy deck

| Câmp | Valoare |
| --- | --- |
| `loyalty_badge_text` | `CUPON ÎN APP` — nu `PREȚ REDUS CU` |
| `discount_figure` | `-30%` |
| `price_full_label` / `value` | `PREȚ ÎNTREG` / `89,99 LEI` |
| `price_member_label` / `value` | `PREȚ CU CUPON` / `62,99 LEI` |
| `unit_price_line` | `62,99 lei/kg` — identic cu prețul, pentru că pachetul e de 1 kg |
| `legal_line` | `Cel mai mic preț din ultimele 30 de zile: 89,99 lei` |
| `footer_line` | footer-ul standard de aplicație, care aici e parte din mesaj, nu semnătură |

## Ce testează

**Eticheta lockup-ului se schimbă cu mecanica.** DNA-ul mărcii fixează „PREȚ CU AFG" ca
etichetă a prețului de membru. Aici prețul nu se obține cu cardul, ci cu un cupon activat —
eticheta trebuie să spună asta. Constanta de brand e *forma* lockup-ului (preț întreg
deasupra, preț redus dedesubt, separate prin filet), nu șirul exact de caractere. Un pipeline
care tratează DNA-ul ca text literal tipărește o etichetă falsă.

**Preț unitar egal cu prețul.** Pachetul e de exact 1 kg, deci `62,99 lei/kg` repetă cifra
mare. Aici e legitim — eticheta de raft o cere — dar e util de văzut cum arată repetiția, ca
reper pentru [brieful 03](03-pepene-landscape.md), unde aceeași repetiție ar fi fost un defect.

**Un footer care nu mai e footer.** „Descoperă toate ofertele din aplicația Carrefour" e la
Carrefour un element de subsol persistent, ignorabil. Într-un brief al cărui obiectiv e
instalarea aplicației, același text e mesajul principal. Merită urmărit dacă randarea îl
tratează ca semnătură sau ca argument — dacă îl lasă în subsol la corp mic, layout-ul a
executat DNA-ul și a ratat brieful.
