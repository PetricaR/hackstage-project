# Analiza de conținut YouTube și prezentarea ei

**Decizie (decembrie 2026):** un flux fix în cod, cu `gemini-4-neon` doar în pașii care cer judecată. Nu un agent autonom și nici mai mulți agenți.

## Pașii

1. **Cifrele canalului**, calculate în cod (`youtube_radar.analyze_channel`).
2. **Eșantionul** (`pick_videos`): până la 8 videoclipuri peste, la și sub obișnuitul canalului, o colaborare și cel mai nou. Bune și slabe se aleg în perechi de același format; altfel concluzia ar fi doar că un Short nu e un videoclip lung.
3. **Urmărirea**: câte un apel Gemini pe videoclip, 4 în paralel, cu răspuns într-o schemă. Din cele lungi, primele 5 minute.
4. **Sinteza**: un apel care compară fișele. Fiecare idee citează videoclipuri.
5. **Verificări în cod**: cad momentele de după final, ideile fără videoclip real și frazele cu cifre de performanță scrise de model. O trăsătură care apare și la clipurile slabe e marcată „stilul canalului”.
6. **Prezentarea, doar la cerere** (`wbt_agent/content_deck.py`): un apel scrie textul pentru un public (echipă, creator, brand); slide-urile, cifrele și ce are voie să vadă fiecare public sunt în cod.

## De ce așa

- Pașii sunt aceiași la fiecare rulare, deci controlul stă în cod: se poate testa, are cost limitat și se vede unde a greșit.
- Un singur apel mare nu permite verificarea momentelor și nici reluarea: aici o fișă deja făcută nu se mai plătește.
- Modelul nu are unelte și răspunde doar în schemă: ce scrie într-un titlu sau se spune într-un videoclip nu poate declanșa nimic.

## Limite

- Doar videoclipuri publice de pe YouTube. Fără retenție, click sau demografie: API-ul public nu le dă.
- 8 videoclipuri arată diferențe, nu cauze.
- Analiza și fișele citează YouTube: stau în cache-ul API și se șterg după 30 de zile. Prezentările exportate rămân în `var/sessions/exports`.
- Când se schimbă câmpurile analizei salvate, se crește `VERSION` din `content_analysis.py`.
