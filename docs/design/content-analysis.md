# Analiza de conținut YouTube și prezentarea ei

**Decizie (decembrie 2026):** un flux fix în cod, cu `gemini-4-neon` doar în pașii care cer judecată. Nu un agent autonom și nici mai mulți agenți.

## Pașii

1. **Cifrele canalului**, calculate în cod (`youtube_radar.analyze_channel`).
2. **Eșantionul** (`pick_videos`): până la 8 videoclipuri peste, la și sub obișnuitul canalului, o colaborare și cel mai nou. Bune și slabe se aleg în perechi de același format; altfel concluzia ar fi doar că un Short nu e un videoclip lung.
   Utilizatorul poate alege el 1–12 videoclipuri (cu unul singur nu se compară nimic), în interfață sau în chat (`chosen_videos`). Atunci concluziile sunt despre ele, iar analiza salvată a canalului este înlocuită.
3. **Urmărirea**: câte un apel Gemini pe videoclip, 4 în paralel, cu răspuns într-o schemă. Clipurile de până la 5 minute se citesc integral, la 1–3 cadre pe secundă. Cele mai lungi folosesc citirea agentică a lui Gemini (`"processing": "agentic"`, doar în Interactions API): modelul se mută singur pe cronologie și vede și finalul. Apelurile se fac cu `store=False`. Dacă modelul din `WBT_TOOL_MODEL` nu o acceptă, se citesc primele 5 minute și asta apare în interfață.
4. **Sinteza**: un apel care compară fișele. Fiecare idee citează videoclipuri.
5. **Verificări în cod**: cad momentele de după final, ideile fără videoclip real și frazele cu cifre de performanță scrise de model. O trăsătură care apare și la clipurile slabe e marcată „stilul canalului”.
6. **Prezentarea, doar la cerere** (`wbt_agent/content_deck.py`): un apel scrie textul pentru un public (echipă, creator, brand); slide-urile, cifrele și ce are voie să vadă fiecare public sunt în cod.

## ABCD

`services/abcd.py` verifică Atenție, Branding, Conexiune și Direcție, cu criterii adaptate din [ABCD Detector](https://github.com/google-marketing-solutions/abcds-detector) (Apache 2.0, nu e produs oficial Google): setul universal, plus cele de parteneriate și îndemnul rostit.

- Modelul spune doar ce a văzut și la ce moment. Regulile („în primele 5 secunde”, „în 2 feluri”, „de 3 ori”) sunt în cod.
- Un „da” fără moment valid devine neverificabil și nu se numără.
- ABCD e făcut pentru reclame. Fără brand promovat, Branding apare „nu se aplică”, nu zero. Nu există o notă totală.
- Pe canal se compară clipurile peste și sub obișnuit. Prezentarea pentru brand nu conține ABCD.
- Un singur videoclip se verifică în chat, cu `check_video_abcd`.

## De ce așa

- Pașii sunt aceiași la fiecare rulare, deci controlul stă în cod: se poate testa, are cost limitat și se vede unde a greșit.
- Un singur apel mare nu permite verificarea momentelor și nici reluarea: aici o fișă deja făcută nu se mai plătește.
- Modelul nu are unelte și răspunde doar în schemă: ce scrie într-un titlu sau se spune într-un videoclip nu poate declanșa nimic.

## Limite

- Doar videoclipuri publice de pe YouTube. Fără retenție, click sau demografie: API-ul public nu le dă.
- Transmisiunile și videoclipurile de peste 3 ore nu se urmăresc.
- 8 videoclipuri arată diferențe, nu cauze.
- Analiza și fișele citează YouTube: stau în cache-ul API și se șterg după 30 de zile. Prezentările exportate rămân în `var/sessions/exports`.
- Când se schimbă câmpurile analizei salvate, se crește `VERSION` din `content_analysis.py`.
