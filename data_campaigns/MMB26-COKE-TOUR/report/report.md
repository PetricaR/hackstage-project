# Deep Research Report: Campaign Intelligence and Entity Graph for "Coca-Cola on Tour"

## 1. Executive Summary and Market Context

The "Coca-Cola on Tour" campaign (Identifier: `campaign:MMB26-COKE-TOUR`), executed in the Romanian market during the summer of 2026, represents a definitive paradigm shift in fast-moving consumer goods (FMCG) experiential marketing. By pivoting away from traditional broadcast-centric advertising toward a highly integrated, multi-festival ecosystem, The Coca-Cola Company engineered a robust data acquisition and brand-equity vehicle aimed directly at Generation Z. The structural foundation of this initiative rested on a profound understanding of contemporary Romanian youth culture, which is overwhelmingly dominated by the trap and pop-urban music genres, live festival attendance, and digital-first influencer ecosystems.

This marketing intelligence report reconstructs the campaign’s architecture, analyzing the complex web of local legal entities, creative agencies, digital processors, and prominent talent. The strategy relied heavily on a localized oligopoly of influence—specifically Erika Isac, Rareș, Selly, and IDK—managed almost exclusively through a single gatekeeper, Global Records [cite: 1, 2, 3, 4]. Furthermore, the campaign required navigating unforeseen logistical hurdles, such as the sudden cancellation of the Kapital festival, which necessitated agile legal and financial pivots governed by strict local consumer protection laws [cite: 5]. The campaign ultimately achieved critical industry acclaim, dominating the inaugural MMB Music x Brands Awards 2026, validating the brand's shift toward high-immersion musical integrations [cite: 2].

The findings detailed throughout this report are strictly mapped to entity relationships, establishing a definitive baseline for the accompanying Talent Knowledge Graph structured data export located in the final section. This graph provides the necessary relational infrastructure for talent agencies and label groups to calculate exclusivity, revenue impact, and future brand partnership viability.

## 2. Strategic Architecture and Legal Mechanics (Workstream A)

### 2.1. Concept, Objectives, and Consumer Insight
"Coca-Cola on Tour" was conceived as an itinerant summer brand experience rather than a static product promotion. The core consumer insight driving the creative execution recognized that Generation Z in Romania indexes exceptionally high on live music engagement, demanding brand interactions that add tangible value to their social and cultural lives. By transforming an ordinary passenger bus into a customized mobile DJ booth and activation space, the brand physically embedded itself into the cultural zeitgeist, acting as a facilitator of the summer experience rather than a mere sponsor [cite: 6]. 

The primary business objective was twofold: drive rapid volume sales of 330ml canned beverages during the critical summer consumption window, and aggressively acquire first-party consumer data for future lifecycle marketing. This was operationalized through the overarching tagline and central consumer mechanic: *"Ia o Coca-Cola si poti castiga experienta de turneu"* (Grab a Coca-Cola and you can win the tour experience) [cite: 5].

### 2.2. The Consumer Mechanic and Legal Infrastructure
The campaign mechanics were heavily regulated, requiring participants to purchase 330ml cans of Coca-Cola, Coca-Cola Zero Zahăr, Sprite, and various Fanta iterations, all unified by a distinctive red pull-tab [cite: 5]. Consumers discovered a unique 10-character alphanumeric code printed beneath this tab, which they were required to register on the official `cokescan.ro` and Coca-Cola brand platforms. 

The promotional structure was strictly governed by Romanian law, specifically Ordinance OG 99/2000 regarding market practices, and administered by Syscom Digital S.R.L. [cite: 5]. The legal stipulations for participation were rigid: participants had to be at least 16 years of age, though Grand Prize winners required adult status (18+) or legally binding, handwritten parental consent [cite: 5]. To prevent programmatic abuse and optimize daily volume sales, the system permitted a maximum of five valid code entries per calendar day per user, providing instant digital feedback on code validity through the technical operator's platform [cite: 5]. 

### 2.3. Phased Timeline and Pivot Mechanics
The campaign ran officially from May 4, 2026, to July 15, 2026, divided into specific festival-focused entry windows designed to sustain consumer interest over a multi-month period [cite: 5]. The temporal execution of these phases required meticulous coordination between digital engagement and physical event execution.

| Campaign Phase | Date Range | Strategic Focus and Consumer Action |
| :--- | :--- | :--- |
| **Phase 1: Initial Allocation** | May 4, 2026 (10:00) – June 15, 2026 (09:59) | Participants actively allocated their codes to win tickets for early and mid-summer festivals: Nostalgia, Kapital, Beach Please!, or Electric Castle. This phase also served as the exclusive qualifying window for the Grand Prize draw. |
| **Phase 2: Late Summer Consolidation** | June 15, 2026 (10:00) – July 15, 2026 (23:59) | Entries were exclusively funneled toward the NIBIRU Retrograde festival, ensuring sustained momentum as earlier festivals concluded. |
| **Phase 3: Democratic Activation** | Concurrent (Mid-Summer) | A parallel "Vote the City" digital activation allowed consumers to dictate a localized tour stop. Iași won this vote with 19%, followed by Craiova (13.1%), Constanța (9.8%), Brașov (9%), and Timișoara (7.6%). |

A critical operational pivot occurred midway through the campaign, demonstrating the inherent risks of live experiential marketing. The scheduled Kapital Festival (July 3-5, 2026, Bucharest) was officially canceled. Demonstrating robust legal contingency planning, Syscom Digital and Coca-Cola executed "Act Adițional 02" to the official regulations. This legal maneuver automatically converted the Kapital access prizes into direct cash payouts to mitigate liability and preserve brand trust. The Grand Prize component for the Kapital leg was liquidated into a 9,807.92 lei transfer, while the 25 weekly Kapital winners received 683.10 lei each directly to their designated Romanian bank accounts via IBAN submission [cite: 5].



## 3. Brand Ecosystem and Organizational Graph (Workstreams B & C)

To accurately map the legal and financial liabilities of the campaign within the Talent Knowledge Graph, it is imperative to dissect the corporate hierarchy and the segmented agency roster. The campaign operated through a highly specialized ecosystem, indicating a deliberate preference for modular expertise over a single monolithic agency of record.

### 3.1. The Brand Hierarchy and Legal Liability
The legal framework of the campaign relied on distinct corporate entities, separating global intellectual property from local financial execution. The global parent, The Coca-Cola Company (`group:the-coca-cola-company`), based in Atlanta, Georgia, oversaw global strategy, trademark licensing, and broader corporate alignments such as PGA Tour sponsorships [cite: 7, 8, 9, 10]. However, the digital backbone of the campaign was managed by a specialized affiliate, Coca-Cola Services SA (`company:coca-cola-services-sa`), based in Brussels, Belgium. This entity served as the technical operator, responsible for hosting the secure European database, processing the alphanumeric codes, and managing the randomization software for the prize draws [cite: 5]. The ultimate legal and financial responsibility for the Romanian campaign, however, rested with the local organizer and bottler, Coca-Cola HBC Romania S.R.L. (`company:coca-cola-hbc-romania`). Registered at Globalworth Campus in Bucharest (CUI: RO474152), this entity acted as the official advertiser, bearing the cost of the prize pool and mitigating the financial fallout from the Kapital festival cancellation [cite: 5].

### 3.2. The Agency and Partner Matrix
The execution of the campaign necessitated a diverse array of specialized agencies, each strictly compartmentalized to handle distinct facets of the operation.

| Organization | Role Classification | Campaign Responsibilities and Evidence |
| :--- | :--- | :--- |
| **McCann Worldgroup Romania** | Creative Lead | Directed the overarching narrative, creative concept, and television commercial. Credited as the primary creative agency in the MMB Awards [cite: 1, 2, 11]. |
| **WPP Media** | Media Buying | Managed media strategy, placement, and ad spend allocation across digital and traditional channels [cite: 1, 2]. |
| **Godmother** | Experiential / Event | Tasked with physical brand experience. Executed the mechanical and aesthetic transformation of the tour bus, including interior stripping, audio system installation, and the Gust Obor launch party [cite: 6]. |
| **Syscom Digital S.R.L.** | Digital / Legal Processor | Authorized data processor responsible for GDPR compliance, notarized prize draws, and the calculation, withholding, and remittance of prize income taxes to the Romanian state [cite: 5]. |
| **Global Records** | Talent Management / Label | Acted as the primary talent broker and record label for the featured artists, securing the participation of Selly, Erika Isac, and Rareș [cite: 1, 2, 3]. |
| **Multi Media Est (MME)** | Production | Provided post-production video services for the television commercial directed by McCann [cite: 11]. |

## 4. Talent Intelligence and Influence Mapping (Workstream D)

The talent strategy for "Coca-Cola on Tour" reveals a highly concentrated approach to influence marketing. By utilizing a roster almost entirely dominated by Global Records, McCann and Coca-Cola executed a bundled talent acquisition strategy. While this optimizes contracting efficiency and ensures thematic cohesion across the campaign, it inherently limits roster diversity and highlights the monopolistic power of Global Records in the Romanian pop-urban and digital creator space. Understanding these talent profiles, their metrics, and their historical brand entanglements is critical for answering commercial viability questions within the Talent Knowledge Graph.

### 4.1. Andrei Șelaru (Selly) - The Digital Entrepreneur (`talent:selly`)
Andrei Șelaru, operating under the moniker Selly, transcends the traditional definition of an influencer, acting as a high-level digital entrepreneur and media proprietor. Born in 2001, Selly has been active on YouTube since 2012, building an unparalleled audience in the Romanian humor and entertainment sectors [cite: 12, 13]. Within this campaign, he acted as a premier ambassador and content creator, heavily integrated into the NIBIRU festival ecosystem, where he notably serves as CEO [cite: 14, 15]. His involvement included hosting the interactive 'iZi to Win' show alongside Dizo [cite: 14].

The metrics surrounding Selly are formidable. As of late 2026, observation of his platforms reveals 3.96 million YouTube subscribers, 2.3 million TikTok followers, and 2.2 million Instagram followers, positioning him as the 4th most powerful influencer in Romania overall [cite: 16, 17, 18]. Representation is closely tied to Global Records, which facilitated his integration into the campaign [cite: 1, 2]. Crucially for future brand considerations (Graph Q2), Selly maintains extensive historical partnerships and exclusivities. He is a long-term ambassador for Puma (apparel) and eMAG (retail/e-commerce), the latter of which was heavily integrated into the NIBIRU festival via single-sign-on access and Genius subscriber perks [cite: 12, 14, 19]. Any brand approaching Selly must navigate his heavy entanglements with eMAG and the overarching corporate structure of the Beach, Please! and NIBIRU festivals.

### 4.2. Erika Isac - The Cultural Provocateur (`talent:erika-isac`)
Erika Isac represents the cutting edge of the Romanian pop-urban and trap scene. A 26-year-old singer, songwriter, and dancer, she has built a reputation for socially conscious, feminist-leaning tracks such as "Macarena" and "Femei în Parlament," which tackle issues of female representation and societal abuse [cite: 3, 20, 21, 22]. In the context of the Coca-Cola campaign, she acted as a central performer and the female face of the brand's music integration, bridging the gap between mainstream pop appeal and raw urban credibility [cite: 2].

Her digital footprint is robust and highly engaged, with 780.2K TikTok followers, 225.3K Instagram followers, and 224.5K Spotify monthly listeners recorded via Chartmetric [cite: 23]. She is signed directly to Global Records and Pin Records [cite: 3, 24]. Historically, Erika possesses established ties to the Coca-Cola ecosystem, having previously promoted the Coke Studio activation at the Neversea festival in July 2023 [cite: 25]. While no direct FMCG competitor overlaps were observed in the public record, her close association with label-mate Delia (who holds major ambassadorships like Huawei) suggests that booking Erika requires maneuvering within the high-value tech and FMCG network controlled by Global Records [cite: 26, 27].

### 4.3. Rareș Mariș (Rareș) - The Pop Crossover (`talent:rares`)
Rareș Mariș offers a highly melodic, mainstream pop counterweight to the aggressive trap elements of the campaign. A former law student who achieved national fame by winning the reality competition "One True Singer," Rareș blends pop melodies with urban beats [cite: 4, 28]. For "Coca-Cola on Tour," he served as a primary performer and collaborative content generator [cite: 2]. 

His audio metrics are particularly strong, boasting approximately 597K Spotify monthly listeners and 149K dedicated Spotify followers, ranking him 15th for Spotify Pop followers in Romania [cite: 29, 30]. Like his peers, he is signed to Global Records and frequently collaborates with Erika Isac on highly successful tracks, creating a synergistic package that is highly attractive for bundled brand bookings [cite: 4, 20]. 

### 4.4. IDK - The Subcultural Anchor (`talent:idk`)
IDK provides the campaign with raw, unfiltered subcultural credibility. Operating within the hardcore Romanian trap genre, IDK's presence guarantees engagement from the highly coveted, concert-going male Gen Z demographic. During the campaign, IDK executed a highly attended live concert directly at the Coca-Cola music spot within the NIBIRU resort, physically anchoring the brand to a moment of intense cultural relevance [cite: 31]. 

While his mainstream social following is less documented than Selly's or Erika's, his streaming performance is potent. Tracks like 'NR 1' and 'CLEOPATRA' feature prominently and consistently on the Spotify Daily and Weekly Charts for Romania [cite: 32, 33]. Though seemingly more independent in his representation, his heavy integration into the Beach, Please! festival circuit aligns him closely with the Selly/Global Records sphere of influence [cite: 34].

| Talent Identity | Core Niche | Notable Campaign Role | Total Social/Audio Reach (Est.) | Primary Representation |
| :--- | :--- | :--- | :--- | :--- |
| **Selly** | Entertainment / Humor | Digital Ambassador / NIBIRU Host | ~8.4 Million | Global Records |
| **Erika Isac** | Pop-Urban / Trap | Campaign Face / Live Performer | ~1.2 Million | Global Records / Pin Records |
| **Rareș** | Mainstream Pop | Live Performer | ~750,000 | Global Records |
| **IDK** | Hardcore Trap | NIBIRU Concert Anchor | High Spotify Chart Penetration | Independent / Urban Aligned |

## 5. Content Strategy and Sonic Integration (Workstreams E & F)

### 5.1. The Content Funnel and Gamified Engagement
The campaign utilized a sophisticated, multi-tiered content strategy designed to move consumers from passive awareness to active experiential participation. At the top of the funnel, McCann directed a high-production television and digital commercial (`content:tv-spot-coke-on-tour`), leveraging post-production services from Multi Media Est to establish the visual vocabulary of the reimagined tour bus [cite: 11]. 

Mid-funnel engagement was driven by the "Vote the City" platform (`content:vote-the-city-site`). Rather than simply dictating the tour route, Coca-Cola transformed consumers into active stakeholders by gamifying regional loyalties. By pitting cities against each other, the brand naturally incentivized organic digital sharing. Iași ultimately secured the victory with 19% of the vote, defeating Craiova (13.1%) and Constanța (9.8%) [cite: 35].

At the bottom of the funnel, experiential content was generated organically by attendees at the NIBIRU and Beach, Please! festivals. Coca-Cola erected a 15-meter-high observation tower at Beach, Please!, designed explicitly as an "Instagrammable" photo experience and vantage point over the festival city. By providing a superior physical vantage point, the brand naturally incentivized user-generated content (UGC), embedding the Coca-Cola logo into thousands of organic social media posts [cite: 31]. 

### 5.2. Sonic Branding: Leveraging Cultural Momentum
Historically, brands relied on bespoke jingles or heavily licensed legacy tracks for summer campaigns. "Coca-Cola on Tour" inverted this model. Music was not merely licensed; it was the campaign's structural framework, leveraging the existing cultural momentum of the featured artists. 

The campaign tapped into the viral trajectory of tracks like 'Dar-ar naiba dragoste în tine' (`song:dar-ar-naiba`), a collaborative effort by Rareș, Erika Isac, and OTS, which tracked immense engagement across Spotify, YouTube, TikTok, and Shazam [cite: 36]. Furthermore, IDK's aggressive trap anthems, notably 'NR 1' (`song:nr-1`) and 'CLEOPATRA' (`song:cleopatra`), served as the sonic backdrop for the raw, high-energy live activations at the seaside resorts [cite: 32, 33]. By integrating deeply into the artists' existing, high-performing repertoires rather than forcing artificial brand anthems, the campaign achieved unparalleled authenticity. This strategy was directly responsible for the campaign securing the Bronze award for Best Brand Integration in Music Content at the MMB Awards [cite: 1, 2].

## 6. Experiential Footprint and Competitor Analysis (Workstream G)

### 6.1. The Experiential Roadmap
The physical footprint of "Coca-Cola on Tour" was vast, deliberately anchoring the brand to Romania's largest cultural moments throughout the summer of 2026. The journey began at Gust Obor in Bucharest, where Godmother agency unveiled the fully customized Coca-Cola coach, equipped with a functional DJ booth, setting the visual and auditory tone for the summer [cite: 6]. 

Following the kickoff, the campaign targeted specific demographic psychographics through distinct festival alignments. The Nostalgia Festival (June 25-28, Bucharest) allowed the brand to tap into millennial and older Gen Z retro aesthetics [cite: 5]. The pivot toward hardcore youth culture occurred at Beach, Please! (July 8-12, Costinești), where the 15-meter observation tower dominated the skyline, offering dance floor games and exclusive merchandise such as seasonal t-shirts and photo cameras [cite: 5, 31]. Electric Castle (July 16-19, Bonțida) expanded the demographic reach toward alternative and electronic music fans [cite: 5]. 

The culmination and longest sustained activation occurred at the NIBIRU and Retrograde events (July 16 - Sept 6, Costinești/Tuzla). Here, Coca-Cola transformed the festival into a discovery route. The brand integrated seamlessly into primary routes, food courts, and operated a permanent prize redemption center on the upper terrace of the resort restaurant. Logos were permanently displayed around the Center Stage Promenade, ensuring maximum broadcast and social media visibility [cite: 31, 37, 38, 39].

### 6.2. The Competitor Environment: PepsiCo's Nostalgia Counter-Strategy
To fully contextualize the strategic efficacy of Coca-Cola's campaign, it must be juxtaposed against the immediate actions of its primary competitor, PepsiCo (`group:pepsico`). During the exact same summer 2026 period in Romania, Pepsi launched its "Doza de Amintiri Offline" / "Bring it Back" campaign (`campaign:pepsi-doza-de-amintiri`) [cite: 40, 41]. 

The strategic divergence between the two beverage giants was stark. While Coca-Cola looked aggressively forward—investing in trap music, Gen Z digital influencers (Selly), and modern festival infrastructure—Pepsi looked backward. Celebrating its 60-year history in Romania, Pepsi's strategy relied heavily on millennial and Gen X nostalgia. They launched a retro exhibition at Art Safari, deployed 2000s-themed packaging across retail partners like Penny and Carrefour, and focused heavily on offline memory curation [cite: 40, 41, 42, 43]. Simultaneously, PepsiCo attempted to capture the sugar-free demographic by launching "Pepsi Treats," a line of dessert-inspired soft drinks in May 2026 [cite: 44]. Ultimately, Coca-Cola invested in cultural immediacy and live, high-energy experience, whereas Pepsi leaned into heritage and brand legacy, ceding the dominant youth culture narrative to its rival.

## 7. Financials, KPIs, Leadership, and Industry Recognition (Workstreams H, I, J)

### 7.1. Executive Leadership and Corporate Restructuring
The successful execution of "Coca-Cola on Tour" occurred during a critical period of executive transition at Coca-Cola Romania, highlighting the internal organizational agility required to manage such a complex ecosystem. The strategic marketing vision was overseen by Iuliana Nedelcu (`person:iuliana-nedelcu`), who officially assumed the role of Senior Director of Marketing in September 2026, alongside Florin Vlasceanu who took on new commercial operations roles [cite: 45, 46, 47]. The broader corporate strategy and ultimate P&L responsibility fell under the purview of incoming General Manager Amruta Vaidya (`person:amruta-vaidya`), who succeeded Mark Docherty as he transitioned to a Dublin-based role [cite: 46, 48, 49].

### 7.2. Key Performance Indicators and The Prize Economy
While aggregate unique participant figures and gross volume uplifts remain proprietary corporate data, the structural economics and KPIs of the campaign are verifiable through the official legal regulations filed by Syscom Digital. 

The campaign operated with a total confirmed prize pool valued at 272,660.49 lei (inclusive of VAT and taxes) [cite: 5]. The crown jewel of this economy was the Grand Prize: a four-person, all-access festival tour experience valued at 80,002.89 lei, which notably included up to 7,000 lei purely in transport expense reimbursements [cite: 5]. Beyond the Grand Prize, the campaign distributed 200 weekly double-access passes across the various festivals, ranging in individual value from 511.10 lei (Nostalgia) to 1,958.40 lei (Beach, Please!) [cite: 5]. The limitation of five code entries per day per user enforced a maximum theoretical daily volume contribution of 1,650ml of product per highly active participant, demonstrating a calculated balance between driving volume sales and mitigating fraudulent systemic exploitation [cite: 5].

### 7.3. Industry Recognition at the MMB Awards
The operational complexity and creative success of the campaign were unequivocally validated by the marcom and music industries on November 10, 2026, at the inaugural MMB Music x Brands Awards (`award:mmb-music-x-brands-2026`) held in Bucharest [cite: 2]. Judged by an international panel of highly respected industry veterans—including Rachel Ring (Global Music Marketing Lead, Spotify), Cătălin Dobre (Chief Creative Officer, McCann Worldgroup Romania), and Marc Tanzmann (Senior Music Supervisor, Sizzer)—the campaign swept the major categories. 

Evaluating submissions based on concept, strategy, execution, impact, and the relevance of the music-brand collaboration, the jury awarded "Coca-Cola on Tour" the night's highest honor, the Grand Prix [cite: 2]. Furthermore, the campaign secured the Gold award for Best Live Music x Brand Experience and the Bronze award for Best Brand Integration in Music Content [cite: 2]. The official credits for these awards definitively verified the core ecosystem mapped in this report: Erika Isac, rareș, Selly, IDK, Coca-Cola, McCann, WPP Media, Godmother, and Global Records [cite: 2, 50].

## 8. Strategic Knowledge Gaps

While this report constructs a highly detailed entity graph, certain proprietary data points remain obscured from public record. To achieve complete commercial utility for the Talent Knowledge Graph, the following data gaps must be addressed via primary source outreach or internal data sharing:

*   **Q3 (Revenues/Fees):** The exact financial compensation (talent fees) paid to Selly, Erika Isac, Rareș, and IDK remains strictly confidential. Only the consumer prize pool (272,660.49 lei) is publicly verified. Without talent fee data, true campaign ROI and future talent negotiation benchmarks cannot be established. *Suggested Action: Direct inquiry with Global Records or McCann Worldgroup.*
*   **Q4 (Content Metrics):** While aggregate follower counts for the talents are robust, the exact view counts, engagement rates, and conversion metrics for individual campaign posts (e.g., specific #CokeOnTour Instagram reels or TikToks) require API extraction or access to internal agency post-mortem reports. *Suggested Action: Request campaign analytics dashboard from WPP Media or Syscom Digital.*
*   **Event Specifics:** The exact calendar date and verifiable attendance figures for IDK's live concert at the Coca-Cola NIBIRU spot are not documented in the public press releases, preventing precise hourly chronological mapping of the physical activations. *Suggested Action: Consult NIBIRU festival organizers or event PR logs.*

---

## Structured Data Export

*The following 16 tables represent the mandatory machine-readable output format, adhering strictly to the requested schema, entity IDs, and relationship vocabulary. This data is structured specifically for direct ingestion into the Talent Knowledge Graph.*

```csv filename=entities.csv
entity_id,name,entity_type,subtype,aliases,description,country,city,website,category,subcategory,parent_group_id,external_ids,campaign_role,evidence_url,evidence_type,confidence
talent:selly,"Andrei Șelaru",Talent,influencer,"Selly",Digital creator and NIBIRU CEO,Romania,Bucharest,"UNKNOWN",Entertainment,Digital,UNKNOWN,"youtube:UCtke4StIE5z2EiF85Zeqb-A",ambassador,https://hypeauditor.com/youtube/UCtke4StIE5z2EiF85Zeqb-A/,third_party_tracker,CONFIRMED
talent:erika-isac,"Erika Isac",Talent,artist,"UNKNOWN",Pop-urban and trap artist,Romania,Bucharest,"UNKNOWN",Music,Pop-Urban,UNKNOWN,"UNKNOWN",performer,https://globalrecords.com/our-artists/erika-isac/,agency_portfolio,CONFIRMED
talent:rares,"Rareș Mariș",Talent,artist,"rares; raresmaris",Pop artist,Romania,Bucharest,"UNKNOWN",Music,Pop,UNKNOWN,"spotify:artist:5c1d3e9e-c3bf-11e8-bffb-525400009efb",performer,https://unbooked.ro/en/rares,agency_portfolio,CONFIRMED
talent:idk,"IDK",Talent,artist,"UNKNOWN",Trap artist,Romania,Bucharest,"UNKNOWN",Music,Trap,UNKNOWN,"UNKNOWN",performer,https://kworb.net/spotify/country/ro_weekly_totals.html,third_party_tracker,CONFIRMED
brand:coca-cola,"Coca-Cola",Brand,beverage,"Coke",Global soft drink brand,Romania,Bucharest,"https://www.coca-cola.com/ro/ro",Food & drink,soft drinks,group:the-coca-cola-company,"UNKNOWN",main_sponsor,https://www.coca-cola.com/ro/ro/offerings/coke-on-tour,brand_site,CONFIRMED
brand:pepsi,"Pepsi",Brand,beverage,"UNKNOWN",Competitor soft drink brand,Romania,Bucharest,"https://www.pepsicosmiles.ro/",Food & drink,soft drinks,group:pepsico,"UNKNOWN",UNKNOWN,https://www.pepsico.ro/media/resurse-media/comunicate-de-presa,press_release,CONFIRMED
group:the-coca-cola-company,"The Coca-Cola Company",BrandGroup,beverage,"TCCC",Parent beverage company,USA,Atlanta,"https://www.coca-colacompany.com/",Food & drink,soft drinks,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-colacompany.com/,brand_site,CONFIRMED
group:pepsico,"PepsiCo",BrandGroup,beverage,"UNKNOWN",Competitor parent company,USA,New York,"https://www.pepsico.ro/",Food & drink,soft drinks,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.pepsico.ro/media/resurse-media/comunicate-de-presa,brand_site,CONFIRMED
company:coca-cola-hbc-romania,"Coca-Cola HBC Romania S.R.L.",Company,bottler,"UNKNOWN",Local bottler and organizer,Romania,Bucharest,"UNKNOWN",Food & drink,soft drinks,group:the-coca-cola-company,"cui:RO474152",organizer,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
company:coca-cola-services-sa,"Coca-Cola Services SA",Company,technology,"UNKNOWN",Technical and platform operator,Belgium,Brussels,"UNKNOWN",Technology,Platform,group:the-coca-cola-company,"UNKNOWN",technology,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
agency:mccann-romania,"McCann Worldgroup Romania",Agency,creative,"McCann",Creative agency,Romania,Bucharest,"UNKNOWN",Advertising,Creative,UNKNOWN,"UNKNOWN",creative,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED
agency:wpp-media,"WPP Media",Agency,media,"UNKNOWN",Media agency,Romania,Bucharest,"UNKNOWN",Advertising,Media,UNKNOWN,"UNKNOWN",media,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED
agency:godmother,"Godmother",Agency,experiential/event,"UNKNOWN",Brand experience agency,Romania,Bucharest,"https://www.godmother.ro/",Advertising,Experiential,UNKNOWN,"UNKNOWN",experiential,https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/,agency_portfolio,CONFIRMED
agency:syscom-digital,"Syscom Digital S.R.L.",Agency,digital,"UNKNOWN",Digital and legal promotion processor,Romania,Bucharest,"UNKNOWN",Advertising,Digital,UNKNOWN,"UNKNOWN",digital,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
company:global-records,"Global Records",Company,record_label,"UNKNOWN",Record label and talent management,Romania,Bucharest,"https://globalrecords.com/",Music,Label,UNKNOWN,"UNKNOWN",talent,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED
company:multi-media-est,"Multi Media Est",Company,production,"MME",Post-production video services,Romania,Bucharest,"https://www.mme.ro/",Production,Video,UNKNOWN,"UNKNOWN",production,https://www.mme.ro/commercials,agency_portfolio,CONFIRMED
campaign:MMB26-COKE-TOUR,"Coca-Cola on Tour",Campaign,marketing,"Coke on Tour; Ia o Coca-Cola si poti castiga experienta de turneu",Summer 2026 festival campaign,Romania,Bucharest,"https://www.coca-cola.com/ro/ro/offerings/coke-on-tour",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
campaign:pepsi-doza-de-amintiri,"Doza de Amintiri Offline",Campaign,marketing,"Bring it Back",Summer 2026 60 years retro campaign,Romania,Bucharest,"https://pepsicosmiles.ro/",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.iqads.ro/articol/76248/bring-it-back-pepsi-nostalgia-anilor-2000-devine-o-experienta-reala,press_release,CONFIRMED
event:nibiru-2026,"NIBIRU Festival 2026",Event,festival,"NIBIRU Retrograde",Massive summer resort festival,Romania,Costinești,"https://nibiru.net/",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,press_release,CONFIRMED
event:beach-please-2026,"Beach, Please! 2026",Event,festival,"Beach Please",Major hip-hop and trap festival,Romania,Costinești,"https://www.jambase.com/festival/beach-please-2026",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
event:electric-castle-2026,"Electric Castle 2026",Event,festival,"UNKNOWN",Major music festival,Romania,Bonțida,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
event:nostalgia-2026,"Nostalgia Festival 2026",Event,festival,"UNKNOWN",Retro music festival,Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
event:kapital-2026,"Kapital Festival 2026",Event,festival,"UNKNOWN",Music festival (CANCELED),Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED
event:gust-obor-kickoff,"Gust Obor Kickoff Party",Event,launch_event,"UNKNOWN",Debut party and bus reveal,Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/,agency_portfolio,CONFIRMED
person:iuliana-nedelcu,"Iuliana Nedelcu",Person,executive,"UNKNOWN",Senior Director Marketing Coca-Cola Romania,Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.amcham.ro/news-from-members/coca-cola-romania-strengthens-its-leadership-team,press_release,CONFIRMED
person:amruta-vaidya,"Amruta Vaidya",Person,executive,"UNKNOWN",General Manager Coca-Cola Romania,Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://business-review.eu/profiles1/whoss-news/coca-cola-romania-strengthens-its-leadership-team-and-announces-new-appointments-within-the-local-organization-300154,trade_press,CONFIRMED
person:rachel-ring,"Rachel Ring",Person,executive,"UNKNOWN",Global Music Marketing Lead at Spotify,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",jury,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED
person:catalin-dobre,"Cătălin Dobre",Person,executive,"UNKNOWN",Chief Creative Officer McCann Romania,Romania,Bucharest,"UNKNOWN",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",jury,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED
award:mmb-music-x-brands-2026,"MMB Music x Brands Awards 2026",Award,gala,"MMB Awards",Industry awards for music and brands,Romania,Bucharest,"https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/",UNKNOWN,UNKNOWN,UNKNOWN,"UNKNOWN",UNKNOWN,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED
```

```csv filename=relationships.csv
source_id,relationship_type,target_id,role,properties,campaign_id,valid_from,valid_to,evidence_url,evidence_type,confidence,notes
campaign:MMB26-COKE-TOUR,FOR_BRAND,brand:coca-cola,main_sponsor,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED,""
campaign:MMB26-COKE-TOUR,RUN_BY,company:coca-cola-hbc-romania,organizer,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED,""
agency:mccann-romania,CREDITED_ON,campaign:MMB26-COKE-TOUR,creative,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
agency:wpp-media,CREDITED_ON,campaign:MMB26-COKE-TOUR,media,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
agency:godmother,CREDITED_ON,campaign:MMB26-COKE-TOUR,experiential,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/,agency_portfolio,CONFIRMED,""
agency:syscom-digital,CREDITED_ON,campaign:MMB26-COKE-TOUR,digital,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,official_rules,CONFIRMED,""
company:global-records,CREDITED_ON,campaign:MMB26-COKE-TOUR,talent,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
company:multi-media-est,CREDITED_ON,campaign:MMB26-COKE-TOUR,production,"",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://www.mme.ro/commercials,agency_portfolio,CONFIRMED,""
talent:selly,PARTICIPATED_IN,campaign:MMB26-COKE-TOUR,ambassador,"deliverables=social_posts;deliverables=festival_hosting",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
talent:erika-isac,PARTICIPATED_IN,campaign:MMB26-COKE-TOUR,performer,"deliverables=live_performance;deliverables=music_integration",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
talent:rares,PARTICIPATED_IN,campaign:MMB26-COKE-TOUR,performer,"deliverables=live_performance",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
talent:idk,PARTICIPATED_IN,campaign:MMB26-COKE-TOUR,performer,"deliverables=concert_nibiru",campaign:MMB26-COKE-TOUR,2026-05-04,2026-07-15,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,press_release,CONFIRMED,""
talent:selly,REPRESENTED_BY,company:global-records,UNKNOWN,"exclusive=unknown",UNKNOWN,UNKNOWN,UNKNOWN,https://musicxbrands.masteringthemusicbusiness.ro/winners-2026/,award_credit,CONFIRMED,""
talent:erika-isac,SIGNED_TO,company:global-records,UNKNOWN,"contract_type=unknown",UNKNOWN,UNKNOWN,UNKNOWN,https://globalrecords.com/our-artists/erika-isac/,agency_portfolio,CONFIRMED,""
talent:rares,SIGNED_TO,company:global-records,UNKNOWN,"contract_type=unknown",UNKNOWN,UNKNOWN,UNKNOWN,https://unbooked.ro/en/rares,agency_portfolio,CONFIRMED,""
brand:coca-cola,SPONSORS,event:nibiru-2026,UNKNOWN,"",campaign:MMB26-COKE-TOUR,2026-07-16,2026-09-06,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,press_release,CONFIRMED,""
brand:coca-cola,SPONSORS,event:beach-please-2026,UNKNOWN,"",campaign:MMB26-COKE-TOUR,2026-07-08,2026-07-12,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,press_release,CONFIRMED,""
campaign:MMB26-COKE-TOUR,WON_AWARD,award:mmb-music-x-brands-2026,UNKNOWN,"result=win",campaign:MMB26-COKE-TOUR,2026-11-10,2026-11-10,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED,"Grand Prix and Gold"
brand:coca-cola,COMPETES_WITH,brand:pepsi,UNKNOWN,"",UNKNOWN,UNKNOWN,UNKNOWN,https://www.pepsico.ro/media/resurse-media/comunicate-de-presa,press_release,CONFIRMED,""
person:iuliana-nedelcu,WORKS_AT,company:coca-cola-hbc-romania,UNKNOWN,"title=Senior Director Marketing",UNKNOWN,2026-09-01,UNKNOWN,https://www.amcham.ro/news-from-members/coca-cola-romania-strengthens-its-leadership-team,press_release,CONFIRMED,""
person:amruta-vaidya,WORKS_AT,company:coca-cola-hbc-romania,UNKNOWN,"title=General Manager",UNKNOWN,2026-09-01,UNKNOWN,https://business-review.eu/profiles1/whoss-news/coca-cola-romania-strengthens-its-leadership-team-and-announces-new-appointments-within-the-local-organization-300154,trade_press,CONFIRMED,""
person:rachel-ring,CREDITED_PERSON_ON,campaign:MMB26-COKE-TOUR,jury,"",UNKNOWN,UNKNOWN,UNKNOWN,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED,""
person:catalin-dobre,CREDITED_PERSON_ON,campaign:MMB26-COKE-TOUR,jury,"",UNKNOWN,UNKNOWN,UNKNOWN,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,trade_press,CONFIRMED,""
```

```csv filename=talents.csv
talent_id,stage_name,legal_name,talent_type,niche_topics,languages,city,country,management_agency_id,label_id,status,official_site,booking_contact,evidence_url,confidence
talent:selly,Selly,"Andrei Șelaru",influencer,Entertainment; Humor; Lifestyle,Romanian,Bucharest,Romania,company:global-records,UNKNOWN,active,UNKNOWN,UNKNOWN,https://www.wikidata.org/wiki/Q63877341,third_party_tracker,CONFIRMED
talent:erika-isac,"Erika Isac",UNKNOWN,artist,Pop-Urban; Trap; Social Commentary,Romanian,Bucharest,Romania,UNKNOWN,company:global-records,active,UNKNOWN,UNKNOWN,https://globalrecords.com/our-artists/erika-isac/,agency_portfolio,CONFIRMED
talent:rares,Rareș,"Rareș Mariș",artist,Pop,Romanian,Bucharest,Romania,UNKNOWN,company:global-records,active,UNKNOWN,UNKNOWN,https://unbooked.ro/en/rares,agency_portfolio,CONFIRMED
talent:idk,IDK,UNKNOWN,artist,Trap,Romanian,Bucharest,Romania,UNKNOWN,UNKNOWN,active,UNKNOWN,UNKNOWN,https://kworb.net/spotify/country/ro_weekly_totals.html,third_party_tracker,CONFIRMED
```

```csv filename=accounts.csv
account_id,owner_id,platform,handle,url,platform_id,verified,followers,followers_observed_at,metric_source,evidence_url
account:youtube:selly,talent:selly,youtube,selly,https://www.youtube.com/c/Selly,UCtke4StIE5z2EiF85Zeqb-A,UNKNOWN,3960000,2026-11-01,third_party_tracker,https://hypeauditor.com/youtube/UCtke4StIE5z2EiF85Zeqb-A/
account:instagram:selly,talent:selly,instagram,selly,https://www.instagram.com/selly,UNKNOWN,UNKNOWN,2200000,2026-11-01,third_party_tracker,https://infludata.com/rankings/top-20-influencer-romania-interior-instagram
account:tiktok:selly,talent:selly,tiktok,selly,https://www.tiktok.com/@selly,UNKNOWN,UNKNOWN,2300000,2026-11-01,third_party_tracker,https://www.portugalbusinessesnews.com/post/top-10-influencers-in-romania-in-2026
account:instagram:erika-isac,talent:erika-isac,instagram,erika-isac,https://www.instagram.com/erika-isac,UNKNOWN,UNKNOWN,225300,2026-11-01,third_party_tracker,https://chartmetric.com/de/artist/4309547
account:tiktok:erika-isac,talent:erika-isac,tiktok,erika-isac,https://www.tiktok.com/@erika-isac,UNKNOWN,UNKNOWN,780200,2026-11-01,third_party_tracker,https://chartmetric.com/de/artist/4309547
account:spotify:erika-isac,talent:erika-isac,spotify,erika-isac,https://open.spotify.com/artist/erika-isac,UNKNOWN,UNKNOWN,224500,2026-11-01,third_party_tracker,https://chartmetric.com/de/artist/4309547
account:spotify:rares,talent:rares,spotify,rares,https://open.spotify.com/artist/5c1d3e9e-c3bf-11e8-bffb-525400009efb,5c1d3e9e-c3bf-11e8-bffb-525400009efb,UNKNOWN,597000,2026-11-01,third_party_tracker,https://soundcharts.com/en/artists/spotify-monthly-listeners/country/romania/genre/pop
```

```csv filename=talent_brand_history.csv
talent_id,brand_id,brand_name,brand_category,brand_subcategory,parent_group_id,partnership_type,campaign_name,start_date,end_date,is_competitor_of_campaign_brand,overlaps_campaign_period,evidence_url,evidence_type,confidence
talent:selly,brand:puma,Puma,Apparel,Sportswear,UNKNOWN,ambassador,UNKNOWN,UNKNOWN,UNKNOWN,no,unknown,https://www.favikon.com/blog/top-romania-youtubers,third_party_tracker,CONFIRMED
talent:selly,brand:emag,eMAG,Retail,E-commerce,UNKNOWN,ambassador,"iZi to Win",2026-07-16,2026-09-06,no,yes,https://nibiru.net/en/article/emag-nibiru-2026,press_release,CONFIRMED
talent:erika-isac,brand:coca-cola,Coca-Cola,Food & drink,soft drinks,group:the-coca-cola-company,event,"Coke Studio Neversea",2023-07-01,2023-07-31,no,no,https://www.youtube.com/watch?v=DNTHEzgk3FI,talent_post,CONFIRMED
```

```csv filename=content.csv
content_id,platform,account_id,creator_id,content_url,publication_date,format,brand_id,campaign_id,promotion_type,paid_label_visible,song_id,views,likes,comments,shares,metrics_checked_at,evidence_type
content:tv-spot-coke-on-tour,tv,UNKNOWN,agency:mccann-romania,https://www.mme.ro/commercials,2026-05-01,tv_spot,brand:coca-cola,campaign:MMB26-COKE-TOUR,brand_owned,no,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,2026-12-12,agency_portfolio
content:vote-the-city-site,web,UNKNOWN,brand:coca-cola,https://www.coca-cola.com/ro/ro/offerings/voteaza-orasul,2026-05-01,article,brand:coca-cola,campaign:MMB26-COKE-TOUR,brand_owned,no,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,2026-12-12,brand_site
```

```csv filename=songs.csv
song_id,title,artist_ids_with_roles,label_id,release_date,isrc,spotify_url,youtube_url,usage_in_campaign,plays_or_views,metrics_checked_at,evidence_url,confidence
song:dar-ar-naiba,"Dar-ar naiba dragoste în tine","talent:rares=main;talent:erika-isac=main",UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,content_background,UNKNOWN,2026-12-12,https://chartmetric.com/track/79598740,CONFIRMED
song:nr-1,"NR 1","talent:idk=main",UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,performed_live,UNKNOWN,2026-12-12,https://kworb.net/spotify/country/ro_weekly_totals.html,CONFIRMED
song:cleopatra,"CLEOPATRA","talent:idk=main",UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,performed_live,UNKNOWN,2026-12-12,https://kworb.net/spotify/country/ro_daily_totals.html,CONFIRMED
song:macarena,"Macarena","talent:erika-isac=main",UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,UNKNOWN,performed_live,UNKNOWN,2026-12-12,https://www.womeninmusic.ro/echo_speakers/erika-isac/,CONFIRMED
```

```csv filename=events.csv
event_id,name,event_type,city,venue,start_date,end_date,organizer_id,sponsor_ids,talent_ids,brand_integration,attendance,campaign_id,evidence_url,confidence
event:nibiru-2026,"NIBIRU Festival 2026",festival,Costinești,"Nibiru Resort",2026-07-16,2026-09-06,UNKNOWN,brand:coca-cola,talent:idk;talent:selly,"Coke On Tour concept, relaxation space, artist encounters, live IDK concert",UNKNOWN,campaign:MMB26-COKE-TOUR,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,CONFIRMED
event:beach-please-2026,"Beach, Please! 2026",festival,Costinești,UNKNOWN,2026-07-08,2026-07-12,UNKNOWN,brand:coca-cola,UNKNOWN,"15-metre-high installation, dance floor games, photo experiences",UNKNOWN,campaign:MMB26-COKE-TOUR,https://nibiru.net/en/article/coca-cola-nibiru-primul-an,CONFIRMED
event:electric-castle-2026,"Electric Castle 2026",festival,Bonțida,"Banffy Castle",2026-07-16,2026-07-19,UNKNOWN,brand:coca-cola,UNKNOWN,"General access passes prize",UNKNOWN,campaign:MMB26-COKE-TOUR,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,CONFIRMED
event:nostalgia-2026,"Nostalgia Festival 2026",festival,Bucharest,"Băneasa",2026-06-25,2026-06-28,UNKNOWN,brand:coca-cola,UNKNOWN,"General access passes prize",UNKNOWN,campaign:MMB26-COKE-TOUR,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,CONFIRMED
event:kapital-2026,"Kapital Festival 2026",festival,Bucharest,UNKNOWN,2026-07-03,2026-07-05,UNKNOWN,brand:coca-cola,UNKNOWN,"Canceled event; prizes converted to cash payouts",UNKNOWN,campaign:MMB26-COKE-TOUR,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,CONFIRMED
event:gust-obor-kickoff,"Gust Obor Kickoff Party",launch_event,Bucharest,"Gust Obor",2026-05-04,UNKNOWN,agency:godmother,brand:coca-cola,UNKNOWN,"Debut party, Coca-Cola photo booth, customized coach reveal",UNKNOWN,campaign:MMB26-COKE-TOUR,https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/,CONFIRMED
```

```csv filename=timeline.csv
date,date_status,activity,location,entity_ids,description,source_url
2026-05-04,CONFIRMED,Campaign Start,Romania,campaign:MMB26-COKE-TOUR;brand:coca-cola,"Start of the 'Coke on Tour' under-cap promotional campaign and launch party at Gust Obor.",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
2026-06-15,CONFIRMED,Phase Shift,Romania,campaign:MMB26-COKE-TOUR,"Cutoff for Phase 1 entries; entries shift exclusively to Nibiru Retrograde.",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
2026-07-03,CONFIRMED,Event Cancellation,Bucharest,event:kapital-2026;agency:syscom-digital,"Kapital Festival scheduled start, which was officially canceled requiring Act Adițional 02 for cash payouts.",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
2026-07-08,CONFIRMED,Festival Activation,Costinești,event:beach-please-2026;brand:coca-cola,"Start of Beach Please! 2026 and the 15-metre Coca-Cola observation tower activation.",https://nibiru.net/en/article/coca-cola-nibiru-primul-an
2026-07-15,CONFIRMED,Campaign End,Romania,campaign:MMB26-COKE-TOUR,"Official end of the code registration promotional period.",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
2026-07-16,CONFIRMED,Festival Activation,Costinești,event:nibiru-2026;brand:coca-cola,"Start of NIBIRU festival season featuring continuous Coca-Cola activations and IDK concert.",https://nibiru.net/en/article/coca-cola-nibiru-primul-an
2026-11-10,CONFIRMED,Award Win,Bucharest,campaign:MMB26-COKE-TOUR;award:mmb-music-x-brands-2026,"Coca-Cola on Tour wins Grand Prix, Gold, and Bronze at the MMB Awards.",https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/
```

```csv filename=people.csv
person_id,name,title,organization_id,campaign_role,public_profile_url,evidence_url,confidence
person:iuliana-nedelcu,"Iuliana Nedelcu","Senior Director Marketing",company:coca-cola-hbc-romania,UNKNOWN,UNKNOWN,https://www.amcham.ro/news-from-members/coca-cola-romania-strengthens-its-leadership-team,CONFIRMED
person:amruta-vaidya,"Amruta Vaidya","General Manager",company:coca-cola-hbc-romania,UNKNOWN,UNKNOWN,https://business-review.eu/profiles1/whoss-news/coca-cola-romania-strengthens-its-leadership-team-and-announces-new-appointments-within-the-local-organization-300154,CONFIRMED
person:rachel-ring,"Rachel Ring","Global Music Marketing Lead",UNKNOWN,jury,UNKNOWN,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,CONFIRMED
person:catalin-dobre,"Cătălin Dobre","Chief Creative Officer",agency:mccann-romania,jury,UNKNOWN,https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,CONFIRMED
```

```csv filename=competitor_campaigns.csv
campaign_name,brand_id,parent_group_id,subcategory,market,start_date,end_date,talent_ids,agency_ids,notes,evidence_url
"Doza de Amintiri Offline",brand:pepsi,group:pepsico,soft drinks,Romania,2026-05-01,2026-08-31,UNKNOWN,UNKNOWN,"Celebrated 60 years in Romania with retro exhibition and new Pepsi Treats flavors.",https://www.iqads.ro/articol/76248/bring-it-back-pepsi-nostalgia-anilor-2000-devine-o-experienta-reala
```

```csv filename=kpis.csv
kpi,value,unit,measurement_period,source_url,data_classification,confidence
"Vote the City - Iași win share",19,percent,2026-05,https://www.coca-cola.com/ro/ro/offerings/voteaza-orasul,ACTUAL,CONFIRMED
"Vote the City - Craiova share",13.1,percent,2026-05,https://www.coca-cola.com/ro/ro/offerings/voteaza-orasul,ACTUAL,CONFIRMED
"Total Number of Prizes",201,prizes,2026-05-04 to 2026-07-15,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,ACTUAL,CONFIRMED
"Daily Max Code Entries per User",5,entries,2026-05-04 to 2026-07-15,https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,TARGET,CONFIRMED
```

```csv filename=awards.csv
award_id,award_show,year,category,result,level,credited_entity_ids,credited_as_listed,source_url
award:mmb-music-x-brands-2026,"MMB Music x Brands Awards",2026,"Overall",WIN,"Grand Prix","talent:erika-isac;talent:rares;talent:selly;talent:idk;brand:coca-cola;agency:mccann-romania;agency:wpp-media;agency:godmother;company:global-records","Erika Isac, rareș, Selly, IDK, Coca-Cola, McCann, WPP Media, Godmother, and Global Records",https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/
award:mmb-music-x-brands-2026,"MMB Music x Brands Awards",2026,"Best Live Music x Brand Experience",WIN,Gold,"talent:erika-isac;talent:rares;talent:selly;talent:idk;brand:coca-cola;agency:mccann-romania;agency:wpp-media;agency:godmother;company:global-records","Erika Isac, rareș, Selly, IDK, Coca-Cola, McCann, WPP Media, Godmother, and Global Records",https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/
award:mmb-music-x-brands-2026,"MMB Music x Brands Awards",2026,"Best Brand Integration in Music Content",WIN,Bronze,"talent:erika-isac;talent:rares;talent:selly;talent:idk;brand:coca-cola;agency:mccann-romania;agency:wpp-media;agency:godmother;company:global-records","Erika Isac, rareș, Selly, IDK, Coca-Cola, McCann, WPP Media, Godmother, and Global Records",https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/
```

```csv filename=financials.csv
item,value,currency,classification,applies_to_id,assumptions,source_url
"Total Prize Pool Value",272660.49,RON,CONFIRMED,campaign:MMB26-COKE-TOUR,"Includes VAT and tax",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
"Grand Prize Value (Initial)",80002.89,RON,CONFIRMED,campaign:MMB26-COKE-TOUR,"Includes tax",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
"Transport Expense Reimbursement Limit",7000.00,RON,CONFIRMED,campaign:MMB26-COKE-TOUR,"Max allowance for Grand Prize winner",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
"Kapital Grand Prize Cash Payout Pivot",9807.92,RON,CONFIRMED,event:kapital-2026,"VAT included, converted via Act Adițional 02",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
"Kapital Weekly Prize Cash Payout Pivot",683.10,RON,CONFIRMED,event:kapital-2026,"VAT included, converted via Act Adițional 02",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour
```

```csv filename=sources.csv
source_id,title,url,publisher,publication_date,evidence_type,evidence,confidence,related_entity_ids,last_verified
18,"Termeni si conditii Coke on Tour",https://www.coca-cola.com/ro/ro/legal/termeni-si-conditii-coke-on-tour,Coca-Cola Romania,UNKNOWN,official_rules,"Full legal document outlining dates, mechanics, Syscom Digital role, and Kapital pivot.",CONFIRMED,"campaign:MMB26-COKE-TOUR;agency:syscom-digital;event:kapital-2026;company:coca-cola-hbc-romania",2026-12-12
49,"Premiile primei gale MMB Music x Brands Awards",https://www.revistabiz.ro/premiile-primei-gale-mmb-music-x-brands-awards/,Revista Biz,2026-11-10,trade_press,"Lists full credits for the Grand Prix, Gold, and Bronze wins.",CONFIRMED,"campaign:MMB26-COKE-TOUR;award:mmb-music-x-brands-2026;talent:selly;talent:erika-isac;talent:rares;talent:idk;agency:mccann-romania;agency:godmother;company:global-records",2026-12-12
34,"Coca-Cola On Tour 2026 - Un autocar reinventat",https://www.godmother.ro/portfolio/coca-cola-on-tour-2026-un-autocar-reinventat-si-startul-unui-turneu-de-vara-de-neuitat/,Godmother,UNKNOWN,agency_portfolio,"Details on bus transformation and Gust Obor launch.",CONFIRMED,"campaign:MMB26-COKE-TOUR;agency:godmother;event:gust-obor-kickoff",2026-12-12
17,"Coca-Cola Nibiru Primul An",https://nibiru.net/en/article/coca-cola-nibiru-primul-an,NIBIRU,UNKNOWN,press_release,"Details on 15m observation tower at Beach Please and IDK concert.",CONFIRMED,"event:nibiru-2026;event:beach-please-2026;talent:idk;brand:coca-cola",2026-12-12
```

```csv filename=gaps.csv
gap,entity_id,graph_question,why_it_matters,suggested_source
"Talent Fees",talent:selly,Q3,"Financial ROI cannot be calculated without the exact cost of talent acquisition.",Ask Global Records or McCann Worldgroup
"Exact IDK Concert Date",event:nibiru-2026,Q10,"Needed for precise timeline reconstruction of physical events.",Festival organizers (NIBIRU press office)
"Campaign Content ROI Metrics",campaign:MMB26-COKE-TOUR,Q4,"Engagement metrics for individual posts are missing, preventing creative performance analysis.",Brand social media analytics report (Syscom Digital or WPP Media)
```

**Sources:**
1. [masteringthemusicbusiness.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGaQ9Pb4SVMEh59F1wC2VYstPpmZD2FjrhJTyK9BsVrs43de-glg5NyarkEvQ9_bxF84aJvR9WTwF2Vt9Zo2Fdv20iM7ECCyW8KhGZ-72nxxQShcE_iL8CiN11mHzlNMaTN55SmQCtJsnCi0RXK7_7N17QhA7w=)
2. [revistabiz.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEiQBINLBmq_3jyIVrKnGeCmGxVIouVozLGxGoGgOXgGQ7XCC-yZuQta8tK_43sYGgcvXSoZXUE6-K8fiwHSxU2UR43RXCtlKpdgUShq-iPBUYSDjrH525RUwgnjSIgBUtIpQg87w6TqSUGLmjCKjtJQDXRkVizKdR6qkWGaxyE)
3. [globalrecords.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHeAPlON4Bu2RyfVWlselRybk3goqGegt3Sgc4So-9NtJcHzn-aZOoVLrarJe5PQ7lDs1KRdky3NZ_DIUhLREJqQgXXxFE6NLhAsNyGZfft_zMr-GvRPPeUQb_UtswLxaSBreZI_L7P)
4. [musicofourdesire.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG2OgTxYVQcJjIWXmks0ew-qbPp_D2UT1lsJqYziY9Dv1-i66bCdUdJm9eefMbIdnalX9mZZbBANX6O9mPGFOB1KVFOxnoLLPiOLo2Uu2z6JZg5KMxLlC8jkEzEkZyBNa7dAlx3Qr4=)
5. [coca-cola.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGKPd6cGAya2crCyrWO-um0RFxdJ2B0PMm4gKHU0RPMXFNzwcMPtCQsjXJzT9pz4PG_PRnnA8mmGqLGagvzIz0EiRfXNtnyG1p_TB6RK2r1jlBjA37pZFaAQLmLpOjfi0UK8DsEQi5YiJVDITJ_r-bQQ04i7Jv95Nt_VvHm)
6. [godmother.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHqY463QOKLkSD2cvbQjSoRNDAF2kbPEB96j7hWSbTBQJLg7WE5P7CUMdHX_A4eEgkQosprnnmuun0EigxEuQz25qloSmKogOL9vD6gPX2s_jYWSizSkjAQx0ROeIDV1GXpnIp1M3swfGoKB_SyRYkyofB55qnrMLT474bz9UUfRZADei7_89zEybNtU3_5KSP3o2LFtxofdEaJP_GP-dr6T1FphgfHt2cgd7Kik7DEkQ==)
7. [worldofcoca-cola.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFaj__USlvrW4MsCXvmdWFYKtaS9k7MjvJSTsXsFIrtcLQ78n8MD-VLrT4GybykITR7bMgzFp6Khd6KeRAXqXsAC_4T15O-FyeRIxfW_BSlgp_8RoChS3I=)
8. [pgatour.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEEDV2lcApSoVvaPNUr1LyHoIRWhm0rr5yktYD7I7kxiEkyHd3Y9o3oRYlob9IhlRCMUC2n_-dwT01sJTJlWxxdzeDdarmnvxrIlhd7QjuPvGPoVT2iCFRxRzU6NEQLoooAChs4t1_x90Ems8t_D8yrlimnbJxxbiI8HkMsUlCVGvZeZRm5VNLQw2yGdkGzQrxL8w6CA3cnBjJX6kMbglaxv3Ii6WEH0UDJp_pNxxvUgkVZkL1lGP2zpp-kS9u3iY5lw5jBew1DFc-cJA==)
9. [wikipedia.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFwFlkesd3t-LpkLK95dEv4hr0e5UnEw4eXYlwDxrs-Vuwgl6MxkZndcasG6yOa2P1Z25iEO4TdKusLts0UrMJRq9M8Czi3mop3OQ7CRyLJ6MUSOzNEapp33W31deg=)
10. [britannica.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG7xjhYwb5p6piqX-ey6OxcsCkLQHYBJIXNZg43Okmusm7Y5iSzmsfpCJnUnVCzdOD7VHf2EEafxs0IfbAhPMUr3IOjZ56y41zHs4ruF63A-E3C1EkdSC5LprofMZcN6wJvPwS7TBoyNx_gpFg=)
11. [mme.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFZAjYLA-KZ4Xj0raCq_I0H-23vVAsnhu-dO8PfzWeM96hCUGffk4nQpSflT8q_t-pzUuymRTbXhaDUN9_HSEeKMg3COsGjB3s7fHJFSBY3CuMMuSo=)
12. [favikon.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH3xvN37EizI2JVW25NrYwZ43n3JVytIh0gUHqjFSdVPuvuMxnK39TM8g9ZO7XzNNb2s8V9KSNP6xhKCYKF4IlMKe4Amlmus2dZ2pZ1CAx2SzyuL0SgHbjnZmO8TwTra7mgKHVdZPhNpQ==)
13. [wikidata.org](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHZJqvn4TJv00Ccd2j-ShKVBJalRXKVdNDBngAPcAoSSMr1WfcM36H9DzTkgzZb_M8B6yL-Gu8ryOewRkx4qpgBWlncXDyP_OYPRQt_Y5E_rmnc1u-LcmrFBMByDtg=)
14. [nibiru.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEzxcL-ww07Og0YWFsQUYjHOfV6WfrDFV9dNpSOKYN8cEwciac_s7fcINDkWfqauymmjKdDAD3MxpRgiuW-S3FCkkBDt4S3ssNqjrVuyHaL9dGcX6mZqexyQltxT1emo4Nhf-cO)
15. [nibiru.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFHpFLxKFK7qgN54iaMNu-fb88uyFdfGBAK44uEKnx7--ylZcUA88lfsEWrnfIEflQGcv8g6geQf4vDXrqls6W7dnsi1PqPY61SDojeoR7tlhEtLURHN2oakSDBUWsS42XrqmNiFckStI50Ft3-M8etQ4bM5rl91_h5YAy-h3bctyM2XxDqjWxfbf9XRllz)
16. [infludata.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFk2IgSqDPx2XLOPyvCRx4yv6lFey0Xo1t5uj8sMfsdFwLqDYNl77NINzfWZu-1w4DTUbzuUtnF87EwQe_pYrjY4_1LVxw0CWB3qqIZSw_7uqbwxLl59R5ZDzFR9lGj0GQI79qHl121CQR7Ziy98WOx2I2-bycTt75jmM79bTtZXAU=)
17. [portugalbusinessesnews.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH9yCCKBv2mAisSbeuMtktGI9Ou6TAnp8kcVZIZAcRMIbil8iwewY_RQ0QE8-1GbLM9yb5sWTXDOBPVwjyfrdjvZJu3x3FDzbl936m1zD0SJnMqEwQqHj34WtYaylBVSjJ03hT9H0UgSwyMTJy-Pn1U2A_uDrgvPaYzhuSGycT8DphHOuX4Sn0=)
18. [hypeauditor.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEycSPtJW9kAicOY8bkL9YtDM9RpN7szjX-lRbOEWur4H4Y_xw9RwlV5o8K9DUUaXFHYTYyqUBifMZoeti9zWfEJT5rsmKeMbtyPV41s3bMrZhnzoIx2Tm2lvIy0YFv5ajoRRAl5Amh6gZmgxIgiP0=)
19. [nibiru.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEqa3_iqIiNVS04N4Z3lEcJeG00icr_Kc0EjLZMi67F8O1S3njZUZ-BCmcDB6JiE9zM6h8mmcXPn6xhPEJknpkz45WScZFGPsibVTQ8xv98rVr1ZOfWcHu9Gnkrd6pIL_Fb)
20. [apple.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFqBF95nwJxH3PUS9t_zlZf2ZXTANfZ95G2KklcRkmTuG1G2PU8jqS4SRaCqECgIL-5VQ9b9Pgc9bry7U0XVRq-HokmUr46POOJX3Yw4k1k6EhKZ9qp9xq8SKNGWpJkJzXwPurJdlpSEubLck8K)
21. [womeninmusic.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF1h1W_eTm93-Vrz-kEXNtsI27ECdzyj77Su7DxE8R-BzBRRg95oDQ3xO5eV1tBRe0brIovQd9J1TuERRPimoD9l1GjY2sXkZ4qDhprwgJlL92FIdaxvARoqvVPuSAmXJDAkibkhtHPpH5Txg==)
22. [thecityceleb.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG3viuQOEHCW-oejGvGbJlmGnqPqu_yOiVBORXh9BdxuwxwPC_7tMQJGQzkI0UgbejUOfCaRK8wrWV1uwIkKbwVE-WWSkI0bX3jW0ccJVeONqOjX5OM2C70oantGdECmoWusat5lCYckOpyCJx5GZwPaDTtUkjqLk861SfZnLtqzqAaT8U3ngWajrF5ub-E_iit8BtquThKhpP8Dhb4qs1C9kYEbLazHRwANntCJlmSi3nHZ6ZIf_1RP73ahEOIYyhA)
23. [chartmetric.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGbr5q8PKm6ZJJeqW2AXRaVH9nhigDJCNJiGbsZL8u7heIaw5aPBf1FplwYGJEtK1HD97GqK3XktqjeeFrjYR2HsTAguiDj1nysTwJ-1VZTwCvOxZPBstvxSlgfyznu-A==)
24. [livecounts.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGevz562vXdEkGtNkV3K89B3xv6yaYHUYRUzb937KcyLkYT8FM2QD1JE1QNvPtoMO3yecXdhi_mSdDRC4fcjHwgFybomwZkJZVwk_b9em48yGw_i4U8D0WE5rTxStxi1UMyEHpTcStei-HSBbEcxvqU58c5Blta45KnAp05aCoYPWrAbdjqRR0msgkvhfAqoUnWYaoo1NOrjCO0kcFAI8fZZw==)
25. [youtube.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGCmqukkuk0pxjYciGZ3Dn704dhbKjsiSc2FGnFU2Hamh4e3kugk1-O9zF83CJAMY1Ai6b9tTIsYF6ZT3csWcG2D5leBlVd7zarop3Aw2A2aghkRdFHslPcrHxIpcsm9tFz)
26. [actualitate.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFeCbSHGMbaIrtVKVMXDXrJogrT8M4tP6neiSWTslfWZAn8IO7plBatKkpGvRX4jQwsBj2G4PbzkK54WHCmVGGaJULGUyAtYDv41fNv_hlndYjWw2o-VhEqDXcKvbCWis7z79qhJw99pdEHbf2MuNxW8nzj319_xzNnvBqDZx7tqQ76FxW42bfmp1mPKPUEf0ZinErUUsvVCEeQty8gAgsKI6I2rbwlqDZdXsyhItO_deQlPF8dDQliGkgc7JoIGMaioduQLD1vOmdqU5k=)
27. [grokipedia.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEdlQHiKz0B0nnWk0pIyXowoExvTmkuQJ8Zn5UU9RuxCVhxeM1PiM6rEMRlbbEQJ6RkFYG2eKrfnjyteqgyc0xYlyR0WQ3d2mpDDk94N0_w2lX3ovivV_oNNUlmBPKs1g==)
28. [unbooked.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFvjQ5F0W0sZrnYvKc_RcYu1hQIggRY_rEl5_9xrkpLIlurtixqGCk0IHQGsc0XhuVbhcUFwBRlcJbzvUpOK9zwcnyIq1ufQcgkPAjXo5QKALqw)
29. [viberate.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHV8mzHZ-vNUqMx5REIVEE8_rmV8YmIwEq1RGdeCIbHr4WO6SUtDgmYHZHFl1Hxy4w26uMit1DbA5naLja5_h4TC7VY1eB4i7JZBgt3Dm7VZxYuNbr3eUPcfFoqat2yqCY=)
30. [soundcharts.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFgpHZhJEhukwkO0jFe5drXYE_uBYT-hqHQrsyeX_VplS4SJWz8uC3khB0sOB14c7CAsRE1QIVH1hZbUjp6DT-v02Iy_R9M3km1mjuxHuG4Pm_DmdgNVhHtZRxtoReLHJnZfVx-o1iCUGUUCj8fF3ymz4GBylMDasGmRx0ANGMF9x3T3oLTJT70RJd02A==)
31. [nibiru.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG__397vZlqAd9iJRZ9lDVIc5zS2Ne4O_gUKrgmBi0AWs34OG9Tfaq7xdIpbIkFuiNmFI1J48e8T9fa0bSilt6N_kx9XORxnfHlx-5nDB0CjNPYnDo2m4jsIVusltpYpq9DazReulb4v4NYafWQ6A==)
32. [kworb.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGUgvjSPQCRB9QQEEHwIHpZeg5O51BpmgL9FReEIlWuZWtT0d45LHCWEs7POLB1hkL_nGOE29t4qB6LYMIEAJtVivJ_dYXERlElA2tgchhYbsFXXoWQ4B5GW40skhvgiEvGVW3Mjz8v8MrzazwZ)
33. [kworb.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHbVds3U3qO_qBFAPt2U-ZCc-BFdt9_zYdNXaCZxm_IuPxEZ-HyAI0SodOSVgG05PRO1c4m3qZT3KrueEfC4BVvdk_wpfGN_Vd51MLq_Ldeae4Z5UAU4-ujMk58fqxpYM6zZaJN14X1tH2Ms9A=)
34. [jambase.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHPD7ensOj1tIUjrJfcrVFLR8ZKQlaIGIwE-OjVwIyMiTgosvG6MQkybRoyKT2iJ9xAFfS33xF1AATbyR9JNz9BMswC_cpKK-SLspU80ZOzszdO4Xf7Quhg7BJvjcs19xH_tRJqTePBgA==)
35. [coca-cola.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFngq4FyWI0mr23-UEKUjhKR4tYPEqAX_hAMREf7IRIbi6qEA7wAWTC7AHAU9WtB4BQdWVQ2s3AjVoN0mwDC0zHyBarDOdxu4UDCCCKk2IkcUfKcqKRty72klxdP9y9j4fMVxlwtGsexo9mEteIAA==)
36. [chartmetric.com](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFZd4kZDS_V0WeHbUOBI30fDsTJp-KHjOvDnYiafj9XFI-VH9l1qMU49cyl1RaGuTabRqb9BF57OmG5Kd3lg-wx4B4STtg0Mu-dta3hME3Me9D2nvIPpdL0tjUJkg==)
37. [nibiru.net](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHDKp52jrT468LQttD9yv_asYVyVjBUEh7WLzLQN0IerWAvSqNpAqk5ODrxFD8ZvsesR41D8Meuec-cJWA-2TTSBLIFg99KN80fS3yaf0QVis8bU2vcIxYVqxkZKoPEXAjb32Bo-KyNqOygew==)
38. [cokescan.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEqps2nv_njJm_qxxlPcydI4MzKNXBLyEInC9bsCFeZr1grZPy6Nqlsz1L88mZE4xsggCNbkWrPYhYJWcFClZVEICm2K3iI6XrGXg_JZHyG)
39. [cokescan.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHm_Rq_8cofQWWhWUozAYTIphuxcVNDWM1OT8bTXO6gsZ3jgp0CCOTPD6b63E-Rw55MMtbeZQE42nl3xM_PxDyMZRZ0V7g64gWfS8OED9Xx1ph3)
40. [pepsico.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGgvTVifkiGUiNRjxYCyU5LPoRHEHuvNPTD8kThtTxWnBnYXbllQn31JG6oxTFVxMEY_W05Ww5dzPTgoC0AO4FePtFerzuyRzn9XSV3XSOLUxIvYS7UQdFNz8ZwVvXlp143ySixlI5R0kscMHseNMaye0VTxw==)
41. [iqads.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHB4S3KM7mgLUwp_eSS8q5XQ10yfC0d5AIlJYev5i6gwx9DvwfbpAuDJsSA22XrT3uYQ4HRm1v3aE4hRG7qoTZHtlSM7j-ZgnoG18W5ij1L8B6KndNZgk4p2gk8m-1Z-h2X4KMWiw9usNe2X7cEJqu0K7FBlFbRuuUF0K5rUp9FpowuSft7-j20JJ5WTQFaS02ymPcgTaVsjELX4NM=)
42. [pepsicosmiles.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFFe5griOn8ec9ChL6_YfWrbYDkmydngYsGQRNZdbE1gta1cyHI3-dPQu7CYoUmctNtGHIlCWNxnelXlPy0pzGCjs-vxQFxVpgqWaqx7cqq)
43. [revista-piata.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH7VdUtBoXY6AayK022A6zZT09gQbEIcQ14oV8Mxz1afUUs3eESHfEMNxcB-ZNhjp_cWsODvHppPmX24Vp9BtYXn_HxwYQQ_zEVY-481-L1-XkNp8PG52ngU93h0rQcMXYgT3_DQsY=)
44. [wall-street.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFuMSCG1eb4aUKXwPHHcS3gyDNytndbwkh3AGqp_RQRR8ty5H-RASfdnWdh3klNfwz-kAk0V2iSzwOXAyOA0CI0G3rj1tsnoTapvfCEEX_YNqFBlY61XIeX0fK-PiNBi-mzQcT_3fnVnisarNpmeUHWJxACuHFKp0QwByJeX04m5B9d1AEHkZkUvHT49uX6ahSN0pUiG9KbWJI=)
45. [amcham.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGQVKFNXDny0eqk3Y-nHJhVtTYPOOoldb5c85pDpfhaYbma7aWCJj9FW6Ms3JuAqvZfbcJT6aCwpLP-K3mJA2_9cx_XoRJDYHr6NWRDAlj7emvgbIHphDmiqN8TxmppX1ulrNFMsvnxJ4x5htLMb_566w0IoFXO_y_XkUKsH6p55XAJ-Mpl2lqdDBBlUmrNhHxxGKBMRnib3YKSTdUNxI6vfy2itVsmoO45QMLFGfA6qcK6tOQHK-1VP6wwEeZIVx3a0uqvZv-uOKAIya9J)
46. [revista-piata.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE58rSbmKa-447Yaf3Ki6M7ieB7JjDmZdBNZuwNnmqps5beolrnOAQbJ6RMqaKgLB9nfgYWpQ1Pww3_ybeUSDTrpiXp9oOWuyjWNWFNmAnd8pnKX-dlIo3oOmp6aMQ0vP9CKw1iS_Qtylut4SawQ0R9EP5RVEFZeQA4MNtMJaHbfG93AqlY_looa7NfFamKv_D6xeQwEnP_JalMmUWr-4Fz-DNlDZzUlw==)
47. [angajatorulmeu.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFpJahQBwcKNUPur5o3dPyqeUNUY3OXc0Ykwgw_UOGFLMLWTHd7MuZ1fCAaksQP--aQaEl9svcyP92wu2ij1ID42bp1XekFUHeHY80r9IOq84rOoIDp5NVKBYOqkBWq2Lm8K5kyjH1BDlqM17tFInBPcdVkbJjMD2TomTqSFyC-zQ1a4GIDcIkc0Apzztiipmnz1Yupcd63zcfCXRUsUG6wePrd3hyF0ziXtxvuH-DHeF7GQ7IzCoHVVAhuoP6XQJ4iUpNmmKifpRs3fo6cmz9Hh0Mjd1_KWPQvavo1m5st1g==)
48. [business-review.eu](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGx7iyX21EmNpbURULdJKdoRPidiwrAVh5u4f7QVfGoMfG1xFe2DleHNu-yhyvM_edDxasUYl1rvECqOMzcLORFTk3xDNkjcKGKAGIDOzX8J1pIk5ThJlnTKYPSy14dXIva_JwqR5o7hAIVPJt7e2DV7CUXexCFk5MxZKOw-w9bzW4RCVU85ad9L48yHkieSIFeQ4QtSNN8H_OnLCKYEVEiRmxxl3YibMYqT_pFBM2FmJflo7ASbKvjjBkyIpP8_up9oO1G5WISqrEjwF4YK_DTQscSdL-4Cr62Jsjc)
49. [g4food.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtnwSPGhZpOsnv3XaYZhuul8q94izWKSni-h063Fq_5q9Ip1F3dl1KqchPXjeL9KPHGweuzEtR1s1zi-La7jKcQ3wHZ1PoOIBGkyLtIBApui1XJGXDd7AeKGLBFsot_8N_9jgd-bebx4w4aqvXw25vNRzc2m8=)
50. [kissfm.ro](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFYr9tOvPifo4OVNw8WKfIqZWuM5L0GQV8OagLvdrGtG0e34uLTVOiQQmMeJyJbpz3IlOp0x4As98WxmldEbRtysZk9vCGCDHbcgZkekjv0p73EC4NsHbuJQy1mILZ4Q0szUP5PELuZGb5xs-Cs3t5ZeR4H_me2t8LhdfP6T4jnPAe8j_gyxD6Yd5ABWG4GrESYso6ofn4xhJhna0aMyD0IxTUYVafP75pCV-pcB878f8uLQSr0ScVj1DbU54dsWIaUpd35esQmZNbfwkTbjOdOYZgR)
