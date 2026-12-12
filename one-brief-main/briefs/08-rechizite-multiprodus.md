# 08 · Rechizite școlare — brief cu mai multe produse

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 9:16 — 1080×1920, story |
| Channel | Social — Stories |
| Language | RO |
| Mechanic | −25% pe toată categoria |
| Packshot | Feed promoții → web, doar pentru eroul briefului |

## Brief

```text
Campanie rechizite școlare: −25% cu card Act For Good la toată categoria de
rechizite, valabil 26 august – 8 septembrie 2026.

Produsul erou al vizualului: Ghiozdan școlar Herlitz Ultimate, 30 L,
preț întreg 199,99 lei, preț cu card Act For Good 149,99 lei.
Cel mai mic preț din ultimele 30 de zile: 199,99 lei.
Menționate în copy, fără packshot: caiete Pigna A5, penare Faber-Castell,
seturi de creioane colorate.

Story 9:16 pentru părinți cu copii de școală primară și gimnaziu, ton optimist,
energic, fără să fie infantil — cumpărătorul e părintele, nu copilul.
CTA „Vezi toată oferta în magazin".
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `offer_mechanic` | −25% cu Act For Good pe categoria rechizite, 26 august – 8 septembrie 2026 |
| `products` | `["Ghiozdan școlar Herlitz Ultimate, 30 L", "Caiete Pigna A5", "Penare Faber-Castell", "Seturi de creioane colorate"]` |
| `audience` | Parents of primary and secondary school children |
| `tone` | Optimistic, energetic, not childish |
| `format` / `channel` | `9:16` / Social |
| `cta` | Vezi toată oferta în magazin |
| `open_questions` | — |

## Copy deck

Descriptorul poate purta un singur produs — `Ghiozdan școlar Herlitz Ultimate, 30 L` — iar
lockup-ul de preț îi aparține lui: `PREȚ ÎNTREG 199,99 LEI` / `PREȚ CU AFG 149,99 LEI`.
`discount_figure` e `-25%`, procentul categoriei, care se întâmplă să difere de reducerea
efectivă a eroului (−25% exact, în cazul de față — verificați că rămâne așa dacă schimbați
prețurile).

## Ce testează

**Patru produse, un singur slot de packshot.** Lista `products` are patru intrări, iar stage 8
compozitează un singur packshot. Ordinea contează: eroul e primul, cascada de sourcing caută
doar pentru el, iar celelalte trei trăiesc exclusiv în copy. Un pipeline care încearcă să
așeze patru produse într-un slot rezervat produce fie un colaj, fie un produs generat care nu
e fotografia nimănui.

**Procent de categorie versus preț de articol.** „−25% la toată categoria" și „199,99 →
149,99 lei" sunt afirmații diferite pe același vizual. Badge-ul comunică categoria, lockup-ul
comunică ghiozdanul, iar dacă cifrele nu se acordă între ele, vizualul e înșelător chiar dacă
fiecare cifră în parte e corectă. E cazul în care verificarea copy deck-ului împotriva
briefului contează mai mult decât verificarea artwork-ului.

**Ton pe două ținte.** Cumpărătorul e părintele, utilizatorul e copilul. Instrucțiunea
„energic, fără să fie infantil" e exact genul de nuanță pe care stage 6a trebuie să o ducă în
`avoid` — unghiul generic pe care brieful l-ar produce altfel, declarat ca să poată fi respins.
