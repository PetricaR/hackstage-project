# 07 · Telemea Delaco — pagină de catalog

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 3:4 — 900×1200, catalog / print |
| Channel | Catalog tipărit |
| Language | RO |
| Mechanic | −30% cu Act For Good |
| Packshot | Feed promoții → web |

## Brief

```text
Telemea de vacă Delaco, 400 g, țară de origine România.
Preț întreg 17,99 lei, preț cu card Act For Good 12,59 lei, −30%,
valabil 22–28 iulie 2026. Cel mai mic preț din ultimele 30 de zile: 17,99 lei.
Preț unitar 31,48 lei/kg.

Pagină de catalog, format 3:4, cumpărători de 35+ care citesc catalogul săptămânal.
Ton clasic, informativ. Densitate mare de informație: în catalog prețul și gramajul
se compară între produse, deci lockup-ul de preț și descriptorul sunt prioritare
față de headline. Headline scurt, maximum două rânduri.
Fără CTA — catalogul nu duce nicăieri.
Obligatoriu: logo Carrefour, badge Act For Good, interval de valabilitate, footer.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `offer_mechanic` | −30% cu Act For Good, 17,99 → 12,59 lei, 22–28 iulie 2026 |
| `products` | `["Telemea de vacă Delaco, 400 g"]` |
| `audience` | Catalogue readers, 35+ |
| `tone` | Classic, informative |
| `format` / `channel` | `3:4` / Catalogue |
| `cta` | `null` — suprimat explicit |
| `open_questions` | — |

## Copy deck

Toate câmpurile de preț sunt populate, headline-ul e cel mai scurt din setul de briefuri:
maximum două rânduri, sub un descriptor și un lockup care ocupă mai mult spațiu decât el.

## Ce testează

**Inversarea ierarhiei.** În toate referințele Carrefour headline-ul domină cadrul, rotit și
pe mai multe corpuri de literă. Un catalog inversează asta — cifra se compară cu cifra de pe
pagina alăturată, iar headline-ul e etichetă, nu titlu. Brieful cere explicit inversarea, deci
matching-ul din stage 6 nu trebuie să o poată suprascrie: e testul că brieful bate tehnica
extrasă din referințe, nu invers.

**CTA absent.** Un `cta: null` cerut explicit e diferit de un `cta` nedeterminat. Primul
înseamnă „nu tipări niciun CTA"; al doilea ar fi trebuit să fie o întrebare deschisă. Dacă pe
artwork apare „Doar în Carrefour" pentru că așa arată toate referințele, e o scurgere din
biblioteca de referințe în copy deck.

**Print, nu ecran.** 3:4 la 900×1200 e sub ce cere tiparul; formatul e livrat ca proxy de
layout, iar rezoluția finală e o etapă de producție separată. Merită reținut înainte de a
trimite rezultatul la tipar.
