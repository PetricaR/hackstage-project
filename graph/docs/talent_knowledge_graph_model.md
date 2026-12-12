# Graful de cunoștințe pentru talente: modelul complet

Acest document descrie ce ar trebui să conțină graful `talent_knowledge_graph` (BigQuery, `warehouse_dev`) ca să aibă valoare comercială reală. Pentru fiecare element arată ce există deja, ce e parțial și ce lipsește.

**Starea de azi (decembrie 2026):**
- 457 de entități: talente, branduri, campanii, agenții, companii, festivaluri și neclasificate, plus 33 de grupuri-mamă ale brandurilor;
- 621 de relații susținute de 798 de dovezi;
- 281 de legături ponderate talent–brand;
- 162 de conturi sociale.

Graful răspunde bine la întrebarea „cine a lucrat cu cine”. Nu poate răspunde încă la „cât a valorat”, „cât a performat” sau „ce urmează să vindem”.

Legendă pentru coloana **Stare**: **Există** = modelat și populat; **Parțial** = modelat, dar cu date incomplete; **Lipsește** = nu există în graf.

---

## 1. Întrebările la care trebuie să răspundă

Fiecare element de mai jos există pentru că ajută la cel puțin una dintre aceste întrebări.

| # | Întrebare | Pentru cine | Ce îi trebuie grafului |
|---|---|---|---|
| Q1 | Ce talente să propunem brandului X și de ce? | Vânzări | Potrivire de nișă și audiență, performanța la branduri similare, preț, disponibilitate |
| Q2 | Poate talentul Y să semneze cu brandul X fără să încalce o exclusivitate? | Juridic, talent management | Contracte cu perioadă, categorie și teritoriu de exclusivitate |
| Q3 | Cât venit aduce fiecare brand, grup de branduri sau talent? | Management | Contracte cu valoare |
| Q4 | Ce conținut a performat cel mai bine pentru o categorie de branduri? | Marketing, vânzări | Conținut cu metrici, legat de brand și campanie |
| Q5 | Ce branduri ar trebui abordate și prin cine? | Vânzări | Branduri fără legături, clienții altor agenții, persoane de contact |
| Q6 | Care talente cresc și care stagnează? | Talent management | Audiență în timp, în snapshot-uri |
| Q7 | Ce branduri riscăm să pierdem? | Account management | Activitatea pe brand în timp, pitch-uri pierdute |
| Q8 | Ce piese din catalog merg în campanii și cu ce artiști? | Label, sync | Melodii, featuring-uri, folosirea pieselor în campanii |
| Q9 | Ce talente din piață ar merita aduse în roster? | Management | Rosterele altor agenții și audiența talentelor din piață |
| Q10 | Cât de sigur e un răspuns? | Toți | Proveniență, nivel de evidență și dată pe fiecare fapt |

---

## 2. Noduri (tipuri de entități)

| Nod | Ce reprezintă | Proprietăți cheie | Stare | Prioritate |
|---|---|---|---|---|
| **Talent** | Artist, creator, influencer | nume, alias-uri, roster, **nișă/teme**, **limbi**, **oraș/țară**, **nivel de preț**, **status (activ/inactiv)** | Parțial: există, dar nișa, limba, locația și prețul lipsesc | P1 |
| **Account** | Cont social al unui talent sau brand | platformă, handle, ID de platformă, URL, verificat | Parțial: 102 din 255 de talente au conturi | P1 |
| **AudienceSnapshot** | Audiența unui cont la o dată | followeri, engagement rate, reach mediu, **structura pe vârstă, gen și țară** (agregată) | Lipsește: azi există doar numărul de followeri, la 26 de talente | P1 |
| **Brand** | Brand comercial | categorie, subcategorie, grup-mamă, piețe, site | Există (clasificare marcată „de verificat”) | P1 |
| **BrandGroup** | Compania care deține brandurile | nume, țară, branduri | Există (33) | Gata |
| **Category** | Taxonomie de branduri și conținut (ex. Food & drink → soft drinks) | nivel, părinte | Parțial: există doar ca proprietăți, nu ca noduri | P3 |
| **Contract / Deal** | Înțelegerea comercială talent–brand | tip (ambasador / campanie / postare), **start, end**, **valoare, monedă**, livrabile, **exclusivitate: categorie, teritoriu, perioadă**, status | Lipsește | **P1** |
| **Campaign** | Campanie de marketing | obiectiv, **date start/end**, piață, buget, KPI-uri, agenții implicate și rolul lor | Parțial: au doar anul și participanții | P1 |
| **Content** | Postare, video, story, live, piesă folosită | platformă, URL, dată, format, marcaj de parteneriat plătit, **vizualizări, like-uri, comentarii, share-uri, engagement** | Lipsește: azi apare doar ca URL în dovezi | **P1** |
| **Pitch / Opportunity** | Propunere trimisă unui brand | dată, talente propuse, valoare estimată, **rezultat (câștigat/pierdut)**, motiv | Lipsește | P2 |
| **Person** | Persoană de contact la brand, agenție sau intern | nume, rol, companie, email de lucru | Lipsește | P2 |
| **Agency** | Agenție de talente, creativă, media sau PR | **tip**, roster, clienți | Parțial: 21 de agenții, fără tip | P2 |
| **Company / Label** | Casă de discuri, companie din grup | tip, ce deține | Parțial (3) | P3 |
| **Song / Release** | Piesă sau lansare | ISRC, dată, label, artiști, **stream-uri** | Lipsește | P2 (pentru grupul de labeluri) |
| **Event / Festival** | Festival, eveniment, activare | date, oraș, participanți, sponsori | Parțial: 6, fără date | P3 |
| **Topic / Niche** | Tematica unui talent sau a conținutului (beauty, gaming, food, comedie) | nume, părinte | Lipsește | P1 |
| **Market / Location** | Țară sau oraș | cod ISO | Lipsește | P2 |

---

## 3. Relații

Regulă pentru toate relațiile: fiecare are **perioadă de valabilitate** (`valid_from`, `valid_to`), **sursă** și **nivel de evidență**. Lipsa perioadei a produs conflicte false (rezolvate acum doar la nivel de an).

| Relație | De la → la | Proprietăți | Stare | Prioritate |
|---|---|---|---|---|
| REPRESENTED_BY | Talent → Agency | perioadă, **exclusiv / neexclusiv**, comision | Parțial: există, fără detaliile contractului | P1 |
| SIGNED_TO | Talent → Label | perioadă, tip contract | Parțial | P2 |
| WORKED_WITH / BRAND_TIE | Talent → Brand | ani, tărie, rută (direct sau campanie) | Există (anii au fost adăugați acum) | Gata |
| HAS_CONTRACT | Talent → Contract | rol | Lipsește | **P1** |
| CONTRACT_FOR | Contract → Brand, Contract → Campaign | | Lipsește | **P1** |
| EXCLUSIVE_IN | Contract → Category, Contract → Market | perioadă | Lipsește | **P1** |
| PARTICIPATED_IN | Talent → Campaign | rol, onorariu | Parțial: fără rol și valoare | P1 |
| FOR_BRAND | Campaign → Brand | rol (sponsor principal / secundar) | Parțial | P2 |
| CREATED | Talent → Content | | Lipsește | **P1** |
| PROMOTES | Content → Brand | tip (plătit, gifting, organic) | Lipsește | **P1** |
| PART_OF_CAMPAIGN | Content → Campaign | | Lipsește | P1 |
| HAS_ACCOUNT | Talent/Brand → Account | verificat | Parțial | P1 |
| HAS_AUDIENCE | Account → AudienceSnapshot | dată | Lipsește | P1 |
| ABOUT | Talent/Content → Topic | pondere | Lipsește | P1 |
| FOLLOWS_ON_* | Talent → Talent | platformă, mutual | Parțial: doar Instagram, doar 26 de talente | P3 |
| COLLABORATED_WITH | Talent ↔ Talent | derivat din conținut sau piese comune | Lipsește | P2 |
| PERFORMS / FEATURES | Talent → Song | rol (principal, feat., producător) | Lipsește | P2 |
| USED_IN | Song → Campaign/Content | licență | Lipsește | P2 |
| CLIENT_OF | Brand → Agency | perioadă, servicii | Parțial: fără perioadă | P2 |
| CREDITED_ON | Agency/Company → Campaign | rol (creație, media, talent) | Parțial: rol neclar | P3 |
| IN_GROUP / SAME_AS | Brand → BrandGroup / Brand | sursă | Există | Gata |
| COMPETES_WITH | Brand ↔ Brand | derivat: aceeași subcategorie și piață, grupuri diferite | Parțial: există ca view de conflicte | P2 |
| PITCHED | Pitch → Brand, Pitch → Talent | rezultat | Lipsește | P2 |
| WORKS_AT | Person → Brand/Agency | rol, perioadă | Lipsește | P2 |
| MANAGES | Person (intern) → Talent/Brand | | Lipsește | P2 |
| IN_MARKET | Talent/Brand/Campaign → Market | | Lipsește | P2 |

---

## 4. Indicatori calculați în graf

Datele brute nu ajung. Valoarea comercială vine din indicatorii calculați peste ele.

| Indicator | Ce măsoară | Depinde de | Stare |
|---|---|---|---|
| Tăria legăturii talent–brand | Direct față de campanie de grup | BRAND_TIE | Există |
| Conflicte de exclusivitate | Branduri concurente în aceeași perioadă | Contracte, categorii, timp | Parțial: pe ani, fără contracte |
| **Scor de potrivire talent–brand** | Nișă, audiență, istoric la branduri similare, preț | Topic, AudienceSnapshot, Contract | Lipsește |
| **Performanță pe categorie** | Engagement mediu al unui talent la conținutul pentru o categorie | Content, Category | Lipsește |
| **Cost per engagement** | Valoarea contractului împărțită la engagement | Contract, Content | Lipsește |
| **Venit pe brand / grup / talent** | Bani, nu doar număr de legături | Contract | Lipsește |
| Suprapunere de audiență între talente | Cât de mult se suprapun publicurile | AudienceSnapshot | Lipsește |
| **Momentum** | Creșterea audienței pe 3 și 12 luni | AudienceSnapshot în timp | Lipsește |
| **Risc de pierdere a brandului** | Brand fără activitate de peste 12 luni sau cu pitch-uri pierdute | Contract, Pitch | Lipsește |
| Rata de câștig a pitch-urilor | Pe talent, categorie, persoană | Pitch | Lipsește |
| Centralitate / influență în rețea | Cine conectează grupuri de talente | FOLLOWS, COLLABORATED_WITH | Parțial (doar rețeaua de 26) |

---

## 5. Calitate și guvernanță

Fără regulile de mai jos, graful nu devine o sursă de încredere.

| Regulă | De ce | Stare |
|---|---|---|
| Sursă și nivel de evidență pe fiecare fapt | Ca orice răspuns să poată fi verificat | Există (`kg_evidence`) |
| Perioadă de valabilitate pe fiecare relație | Conflicte corecte, istoric corect | Parțial: doar ani |
| **ID-uri externe** (YouTube channel ID, Instagram ID, Spotify artist ID, ISRC, CUI pentru companii) | Deduplicare sigură, date aduse automat | Lipsește (există doar handle-uri) |
| Proces de deduplicare (`SAME_AS`, apoi unificare la sursă) | Ex. DAAR față de „DAAR lab-created diamonds” | Parțial |
| **Snapshot-uri lunare** ale grafului | Evoluție, rapoarte de ce s-a schimbat | Lipsește |
| **Acces restricționat la date sensibile** (valoarea contractelor, onorarii, contacte) | Confidențialitate comercială | Lipsește: în BigQuery, cu policy tags pe coloane și row-level security |
| **GDPR** pentru persoane de contact și date de audiență | Date personale: temei legal, minimizare, audiență doar agregată | De stabilit înainte de a adăuga Person și AudienceSnapshot |
| Responsabil pe fiecare sursă de date | Cine corectează ce | Lipsește |
| Lista de goluri (`kg_data_gaps`) revizuită periodic | Ce colectăm în continuare | Există |

---

## 6. De unde vin datele

| Date | Sursă probabilă | Cum | Efort |
|---|---|---|---|
| Contracte, valori, exclusivitate | Contracte interne, facturare, contabilitate | Export sau completare structurată | Mediu (manual, o dată, apoi la fiecare contract nou) |
| Pitch-uri și rezultate | CRM-ul echipei de vânzări sau foi de calcul | Export periodic | Mic, dacă există un CRM |
| Persoane de contact | CRM, email (doar contacte de business) | Export | Mic, dar cu atenție la GDPR |
| Conținut și metrici YouTube | YouTube Data API (date publice) | Automat | Mic |
| Conținut și metrici Instagram / TikTok | Graph API Instagram și API-ul TikTok, cu autorizarea talentului (cont business sau creator) | Semi-automat, cu acordul talentelor | Mediu |
| Demografia audienței | Insights din platforme (cu acordul talentului) sau furnizori plătiți (ex. HypeAuditor, Modash) | Automat sau plătit | Mediu, eventual cost |
| Parteneriate plătite ale altora | Meta Ad Library, TikTok Creative Center (publice) | Semi-automat | Mic |
| Piese, ISRC, stream-uri | Catalogul labelului, rapoartele de distribuție, Spotify Web API (metadate) | Export intern și API | Mediu |
| Rosterele altor agenții | Site-urile publice ale agențiilor | Colectare periodică, respectând termenii site-urilor | Mic–mediu |
| Categorii de branduri și grupuri-mamă | `brand_category.csv` (făcut), registrul comerțului pentru firmele românești | Manual și verificare | Mic |
| Nișa talentelor | Bio-uri, YouTube topics, clasificare manuală sau asistată | Semi-automat | Mic |

---

## 7. Ordinea recomandată

**Faza 1: încrederea și banii** (2–4 săptămâni)
- Perioade pe toate relațiile și contractele cu exclusivitate (din documentele interne).
- Conturi și ID-uri externe pentru toți cei 255 de talenți.
- Verificarea clasificării brandurilor (79 marcate „de verificat”, 7 necunoscute) și unificarea duplicatelor.
- Acces restricționat pe datele de contract.
- *Devin posibile:* Q2 (exclusivitate sigură), Q3 (venit), Q10.

**Faza 2: performanța** (1–2 luni)
- Conținut și metrici, începând cu YouTube (API public), apoi Instagram și TikTok cu acordul talentelor.
- Snapshot-uri lunare de audiență, nișa talentelor, pitch-uri din CRM.
- *Devin posibile:* Q1 (recomandări pe potrivire reală), Q4, Q6, Q7.

**Faza 3: piața și catalogul** (2–3 luni)
- Piese, featuring-uri și folosirea lor în campanii; rosterele altor agenții; persoane de contact; piețe.
- *Devin posibile:* Q5, Q8, Q9.

**Faza 4: automatizare**
- Refresh programat și raport lunar de schimbări.
- Scor de potrivire talent–brand, alerte de risc pentru branduri.
- Un asistent care răspunde la întrebări în limbaj natural, traducându-le în GQL peste graf.

---

## 8. Ce nu ar trebui pus în graf

- **Date personale de care nu e nevoie:** adrese private, telefoane personale, date despre minori dincolo de minimul necesar.
- **Demografie individuală a urmăritorilor:** doar agregate.
- **Conținutul integral al contractelor:** doar câmpurile structurate. Documentul rămâne în sistemul de documente, cu un link.
- **Date pe care nu le poate actualiza nimeni:** fiecare tip de date are nevoie de un responsabil și de o cadență de refresh.
