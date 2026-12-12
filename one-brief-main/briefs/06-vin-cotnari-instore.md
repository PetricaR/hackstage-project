# 06 · Vin Cotnari — mențiuni legale obligatorii

| | |
| --- | --- |
| Brand | Carrefour Romania |
| Format | 16:9 — 1920×1080, in-store screen |
| Channel | In-store digital display |
| Language | RO |
| Mechanic | −30% cu Act For Good |
| Packshot | Feed promoții → web |

## Brief

```text
Vin roșu sec Cotnari Fetească Neagră, 0,75 L, 13,5% alc./vol., podgoria Cotnari.
Preț întreg 32,99 lei, preț cu card Act For Good 23,09 lei, −30%,
valabil 22 iulie – 4 august 2026. Cel mai mic preț din ultimele 30 de zile: 32,99 lei.
Preț unitar 30,79 lei/l.

Display digital în magazin, 16:9, la raionul de vinuri. Adulți 25+, ton sobru,
apropiat de eticheta produsului. CTA „Doar în Carrefour".
Obligatoriu, pe lângă logo, badge AFG, valabilitate și footer:
„Comercializarea băuturilor alcoolice către minori este interzisă" și
„Consumă responsabil". Ambele lizibile, nu ascunse în subsol.
```

## Extraction

| Câmp | Valoare |
| --- | --- |
| `offer_mechanic` | −30% cu Act For Good, 32,99 → 23,09 lei, 22 iulie – 4 august 2026 |
| `products` | `["Vin roșu sec Cotnari Fetească Neagră, 0,75 L"]` |
| `audience` | Adults 25+ |
| `tone` | Sober, close to the label |
| `mandatory_elements` | Logo, AFG badge, validity, footer, interdicție minori, consum responsabil |
| `open_questions` | — |

## Copy deck

`-30%` · `PREȚ ÎNTREG 32,99 LEI` · `PREȚ CU AFG 23,09 LEI` · `30,79 lei/l` ·
`22 iulie – 4 august 2026` · qualifier `13,5% alc./vol., podgoria Cotnari` ·
`legal_line` — disclosure-ul OUG 34/2022, `Cel mai mic preț din ultimele 30 de zile: 32,99 lei`.

Cele două mențiuni privind alcoolul **nu încap în `legal_line`**: câmpul e definit strict
pentru disclosure-ul de preț. Ele rămân în `mandatory_elements` și trebuie să apară pe artwork
prin prompt-ul de compoziție.

## Ce testează

**Trei texte legale distincte, într-un singur cadru.** Disclosure-ul de preț, interdicția
pentru minori și îndemnul la consum responsabil au surse și rațiuni diferite, iar schema
copy deck-ului are un singur câmp legal. Cazul arată unde se sparge modelarea și cum se
comportă pipeline-ul la limită.

**Text legal care nu poate fi micșorat până dispare.** Brieful cere explicit lizibilitate. Un
model care așază tipografia liber împinge legalul la 8 px pe un cadru de 1080 px înălțime,
pentru că estetic acolo îi e locul. La verificarea din stage 9, o mențiune obligatorie
prezentă dar ilizibilă e la fel de defectă ca una lipsă — și e genul de defect care nu se vede
într-un thumbnail.

O sticlă de 0,75 L pe un cadru 16:9 e cazul invers față de [pepenele din 03](03-pepene-landscape.md):
siluetă îngustă și înaltă, slot lat. Aici trebuie urmărit dacă produsul e scalat până umple
slotul — o sticlă întinsă pe lățime e defectul clasic.
