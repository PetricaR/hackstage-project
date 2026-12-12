/**
 * Ready-made answers for the extraction's open questions.
 *
 * The questions are written by the model, in the brief's own language, so there is no field
 * name to key on — the topic is read off the wording instead. What each shortlist contains
 * is the handful of answers a retail marketer actually gives: the mechanics a promotion is
 * built from, the audiences a campaign is aimed at, the channels it ships to. Anything else
 * is typed in, so the list is a shortcut and never a constraint.
 *
 * The answers are folded back into the brief and re-extracted, so they are phrased as a
 * marketer would write them rather than as codes.
 */

interface Topic {
  /** Matched against the question text, in both languages. */
  keywords: RegExp
  ro: string[]
  en: string[]
}

/** First match wins, so the more specific topics are listed first. */
const TOPICS: Topic[] = [
  {
    // The offer itself — the question this shortlist exists for.
    keywords: /mecanism|mecanic|reducer|ofert|discount|promoți|promotie|preț|pret|offer|deal|price|saving/i,
    ro: [
      '1+1 gratis',
      '2+1 gratis',
      'Al doilea produs -50%',
      'Reducere 20%',
      'Reducere 30%',
      'Reducere 50%',
      'Preț special cu cardul Carrefour',
      'Preț special la achiziția a 3 bucăți',
      'Fără mecanism promoțional — comunicare de imagine',
    ],
    en: [
      'Buy one get one free',
      '2+1 free',
      'Second item 50% off',
      '20% off',
      '30% off',
      '50% off',
      'Member price with the Carrefour card',
      'Special price when buying 3',
      'No promotional mechanic — brand communication only',
    ],
  },
  {
    keywords: /public|audien|țintă|tinta|shopper|cumpărăt|cumparat|target/i,
    ro: [
      'Familii cu copii',
      'Tineri urbani 18-34 ani',
      'Cumpărători seniori',
      'Deținători de card Carrefour',
      'Cumpărători atenți la preț',
      'Toți clienții magazinului',
    ],
    en: [
      'Families with children',
      'Urban shoppers aged 18-34',
      'Senior shoppers',
      'Carrefour cardholders',
      'Price-conscious shoppers',
      'All store customers',
    ],
  },
  {
    keywords: /\bton\b|tonul|tonalit|registru|voce|tone|voice/i,
    ro: [
      'Urgent și promoțional',
      'Cald și orientat spre familie',
      'Prospețime premium',
      'Energic și jucăuș',
      'Sobru și informativ',
    ],
    en: [
      'Urgent and promotional',
      'Warm and family-oriented',
      'Premium fresh',
      'Energetic and playful',
      'Plain and informative',
    ],
  },
  {
    keywords: /canal|mediu|plasare|difuzare|channel|placement|where.*(run|appear)/i,
    ro: [
      'Ecran digital în magazin',
      'Feed Meta (Facebook / Instagram)',
      'Notificare în aplicație',
      'Newsletter',
      'Catalog tipărit',
      'Banner pe site',
    ],
    en: [
      'In-store digital screen',
      'Meta feed (Facebook / Instagram)',
      'App push notification',
      'Newsletter',
      'Print catalogue',
      'Website banner',
    ],
  },
  {
    keywords: /îndemn|indemn|call to action|\bcta\b|acțiune|actiune/i,
    ro: [
      'Cumpără acum în aplicație',
      'Descoperă oferta în hipermarket',
      'Vino în magazin',
      'Comandă online',
      'Profită de ofertă',
    ],
    en: [
      'Buy now in the app',
      'Discover the offer in store',
      'Visit your nearest store',
      'Order online',
      'Grab the deal',
    ],
  },
  {
    keywords: /obiectiv|scop|objective|goal|outcome/i,
    ro: [
      'Creșterea traficului în magazin',
      'Creșterea vânzărilor la categoria promovată',
      'Lansarea unui produs nou',
      'Activări în aplicația de fidelitate',
      'Notorietate de brand',
    ],
    en: [
      'Drive footfall in store',
      'Increase sales of the promoted category',
      'Launch a new product',
      'Drive loyalty app activations',
      'Build brand awareness',
    ],
  },
]

/** Romanian is the working language here, so it is assumed unless the question reads as
 * English — diacritics settle it outright, and the function words settle the rest. */
function isRomanian(question: string): boolean {
  if (/[ăâîșțĂÂÎȘȚ]/.test(question)) return true
  return /\b(care|este|pentru|ce|acest|această|campanie|produs|oferta)\b/i.test(question)
}

/**
 * Suggested answers for one open question, or an empty list when the question is too
 * specific to shortlist — in which case the field stays free text.
 */
export function answerSuggestions(question: string): string[] {
  const topic = TOPICS.find((t) => t.keywords.test(question))
  if (!topic) return []
  return isRomanian(question) ? topic.ro : topic.en
}
