# 05 · Nutella back-to-school — notă brută, incompletă

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | Nedeterminat → 1:1 implicit |
| Channel | Social |
| Language | EN la intrare, RO la ieșire |
| Mechanic | −30%, fără prețuri |
| Packshot | Feed promoții → web |

## Brief

```text
we need a socail post for the nutella promo, back to school, 30% off with the AFG
card, target families with school kids, shop now, fun energetic feel
```

Atât. Nicio cifră, nicio dată, niciun format, un typo.

## Extraction

| Câmp | Valoare |
| --- | --- |
| `objective` | Drive Nutella volume in the back-to-school period |
| `offer_mechanic` | −30% cu Act For Good |
| `products` | `["Nutella"]` |
| `audience` | Families with school-age children |
| `tone` | Fun, energetic |
| `format` | `null` → 1:1 implicit |
| `channel` | Social |
| `cta` | Shop now |
| `language` | `null` |

`open_questions` — aici e tot conținutul briefului:

1. Ce gramaj de Nutella? (350 g, 750 g și 1 kg sunt articole diferite, cu prețuri diferite)
2. Care e prețul întreg și care e prețul cu cardul Act For Good?
3. Care e intervalul de valabilitate al promoției?
4. Care a fost cel mai mic preț din ultimele 30 de zile?
5. În ce limbă se scrie creația — brieful e în engleză, marca livrează în română?

## Ce testează

Stage 2 corectează claritatea, niciodată scopul: typo-ul „socail" dispare, „back to school"
rămâne o perioadă vagă pentru că brieful nu o datează, iar prețurile lipsă **nu** apar. Stage
3 le ridică drept întrebări și lasă câmpurile `null`; workspace-ul le arată chihlimbariu ca
*not determined*.

Este cazul pentru care există etapa de rafinare, și cea mai scurtă demonstrație a regulii care
ține tot pipeline-ul: un câmp nedeterminat rămâne gol și devine întrebare. Un `-30%` fără
prețuri se randează ca badge cu procent și lockup gol — corect, și vizibil incomplet.
Alternativa, un model care umple `8,99 → 6,29` pentru că aşa arată un preț de Nutella, produce
o reclamă de preț cu cifre care nu vin de nicăieri.

Răspunde la întrebări în workspace și rulează din nou: aceleași cinci câmpuri se umplu, de
data asta din răspunsuri, iar rezultatul e echivalentul briefului 01. Contrastul dintre cele
două rulări e argumentul pentru scrierea completă a briefului.

Comparați cu [exemplu-brief.md](exemplu-brief.md), care e același tip de campanie scris complet.
