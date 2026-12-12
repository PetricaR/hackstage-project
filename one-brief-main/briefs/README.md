# Briefuri de exemplu

Zece briefuri pentru **Carrefour Romania**, plus un exemplu adnotat integral. Fiecare fișier
conține textul de lipit în aplicație — input liber, `Brief.raw_text` — și ce ar trebui să
producă pipeline-ul din el.

Începeți cu [exemplu-brief.md](exemplu-brief.md): e singurul care arată formele JSON complete
pentru extracție și copy deck. Celelalte zece se rezumă la ce e specific fiecăruia.

| # | Brief | Format | Ce testează |
| --- | --- | --- | --- |
| — | [Coacăze roșii](exemplu-brief.md) | 1:1 | Exemplul adnotat — brief complet, zero întrebări deschise |
| 01 | [Cartofi noi românești](01-cartofi-noi-instore.md) | 16:9 | Packshot deja în bază, cel mai lat cadru livrat |
| 02 | [Ceafă de porc iberic Wau](02-ceafa-iberic-story.md) | 9:16 | Badge suprimat prin brief; ton premium contra paletei mărcii |
| 03 | [Pepene roșu românesc](03-pepene-landscape.md) | 1.91:1 | Produs la kilogram, fără gramaj; singurul format randat prin decupaj |
| 04 | [Detergent Ariel](04-ariel-multibuy.md) | 4:5 | Mecanică 2+1, nu procent — fără disclosure de preț |
| 05 | [Nutella back-to-school](05-nutella-nota-bruta.md) | 1:1 implicit | Notă brută, incompletă — cinci întrebări deschise |
| 06 | [Vin Cotnari](06-vin-cotnari-instore.md) | 16:9 | Trei texte legale distincte, un singur câmp legal în schemă |
| 07 | [Telemea Delaco](07-telemea-catalog.md) | 3:4 | Ierarhie inversată: prețul peste headline; CTA suprimat |
| 08 | [Rechizite școlare](08-rechizite-multiprodus.md) | 9:16 | Patru produse, un singur slot de packshot |
| 09 | [Black Friday](09-black-friday-fara-produs.md) | 1:1 | Fără produs — pipeline-ul fără etapa de compozitare |
| 10 | [Cafea Lavazza](10-lavazza-cupon-app.md) | 4:5 | Cupon în aplicație: eticheta lockup-ului se schimbă cu mecanica |

## Acoperire

**Formate** — toate cele șapte specificații din
[services/formats.py](../app/backend/services/formats.py) apar cel puțin o dată, în afară de
4:3; formatul se declară în briefuri prin plasare („display în magazin", „pagină de catalog",
„story"), nu prin raport, ca să se exercite tabelul de aliasuri.

**Mecanici** — reducere procentuală cu card (01, 03, 06, 07, 08), scădere de preț fără badge
(02), multibuy (04), cupon digital (10), procent de categorie fără articol (09), procent fără
cifre (05).

**Sursa packshotului** — deja în bază (01), cascadă de sourcing (02, 03, 04, 06, 07, 08, 10),
niciunul, intenționat (09), produs nedeterminat (05).

**Cifre** — fiecare procent se acordă cu cele două prețuri, iar fiecare preț unitar cu prețul
și gramajul. Dacă modificați o cifră, recalculați-le pe celelalte: pipeline-ul nu verifică
aritmetica briefului, doar o transcrie fidel.

## Cum se rulează

Aplicația pornită (`../app/start.sh`), marca **Carrefour Romania** selectată — sunt seedate de
[seed_carrefour.py](../app/backend/seed_carrefour.py) împreună cu referințele și ADN-ul de
brand măsurat pe ele. Lipiți blocul `text` din brief în caseta de brief și rulați.

În modul stub (implicit, fără cheie API) pipeline-ul merge cap-coadă offline, cu răspunsuri
deterministe: util pentru a verifica traseul, nu conținutul. Pentru copy și randare reale,
setați `GEMINI_API_KEY` și `USE_STUB_GEMINI=false` în `backend/.env`.

Prețurile și datele sunt plauzibile, dar inventate pentru exemplu — nu sunt prețuri Carrefour
reale și nu trebuie folosite într-o creație publicată.
