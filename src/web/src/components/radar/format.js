// Labels, number formats and small rules shared by the radar's views.
import { createContext, useContext } from 'react';

/** What differs between the two radars. The views are the same; they read these words, links and limits. */
export const PLATFORMS = {
  youtube: {
    id: 'youtube', name: 'YouTube', title: 'Talent Scouting YouTube', one: 'canal', the: 'canalul', of: 'canalului', many: 'canale', theMany: 'canalele',
    subs: 'Abonați', subsLow: 'abonați', upload: 'încărcare', uploads: 'încărcări', items: 'videoclipurile', item: 'videoclipul',
    formats: ['Long-form', 'Shorts'], content: true, durations: true,
    missingKey: 'Lipsește YOUTUBE_API_KEY în .env: Talent Scouting nu poate citi canale.',
    limit: 'Cotă YouTube', limitHint: (meta) => `${num(meta.units_today || 0)} din ${num(meta.units_budget)} unități YouTube API folosite azi. O căutare nouă costă în jur de 700–1.000, iar una cu 200 de rezultate cu până la 600 mai mult.`,
    sources: { both: 'Trenduri + colaborări din graf', search: 'Doar trenduri YouTube', graph: 'Doar colaborări din graf' },
    finding: 'Caut videoclipuri în trend și colaborări', checking: 'Verific comentariile, audiența și siguranța brandului', searchTime: 'O căutare nouă durează 1–3 minute, mai mult de la 50 de rezultate în sus.',
    noContact: 'Niciun contact în descrierea canalului. Pe YouTube, emailul poate fi la „Mai multe despre canal”.', about: 'Descrierea canalului',
    audit: 'API-ul public nu arată eticheta YouTube „Include promovare plătită”, deci deschide videoclipul înainte de a concluziona.',
  },
  instagram: {
    id: 'instagram', name: 'Instagram', title: 'Talent Scouting Instagram', one: 'cont', the: 'contul', of: 'contului', many: 'conturi', theMany: 'conturile',
    subs: 'Urmăritori', subsLow: 'urmăritori', upload: 'postare', uploads: 'postări', items: 'postările', item: 'postarea',
    formats: ['Feed', 'Reels'], content: false, durations: false,
    missingKey: 'Lipsește INSTAGRAM_TOKEN în .env: Talent Scouting nu poate citi conturi.',
    limit: 'Limită Instagram', limitHint: (meta) => `${num(meta.units_today || 0)}% din limita Meta pe oră, la ultima citire. Conturile citite în ultimele 7 zile nu o consumă.`,
    sources: { both: 'Google + etichetări din datele noastre', search: 'Doar Google', graph: 'Doar etichetări din datele noastre' },
    finding: 'Caut conturi pe Google și în etichetările din datele noastre', checking: 'Verific audiența și siguranța brandului', searchTime: 'O căutare nouă durează câteva minute, mai mult de la 50 de rezultate în sus.',
    noContact: 'Niciun contact în bio. Pe Instagram, emailul poate fi la butonul „Contact” din aplicație.', about: 'Bio',
    audit: 'API-ul Instagram nu arată eticheta „Parteneriat plătit”, deci deschide postarea înainte de a concluziona.',
  },
};
export const PlatformContext = createContext(PLATFORMS.youtube);
export const usePlatform = () => useContext(PlatformContext);
export const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);
export const isShortFormat = (c) => c.format === 'Shorts' || c.format === 'Reels';
export const formatLabel = (c, p) => p.formats[isShortFormat(c) ? 1 : 0];
export const postUrl = (u) => u.url || `https://www.youtube.com/watch?v=${u.id}`;
/** An Instagram account without enough Reels is judged on likes + comments: feed posts have no public views. */
export const onInteractions = (c) => c.performance?.basis === 'interactions';
export const interactionsOf = (u) => (u.likes == null ? null : u.likes + (u.comments || 0));

export const TIER_LABELS = { emergent: '1k–20k', mid: '20k–200k', mare: 'peste 200k' };
// The graph's topic families (services/taxonomy.py), as an agent would say them.
export const NICHES = [
  ['food', 'Mâncare'],
  ['beauty & fashion', 'Beauty & modă'],
  ['lifestyle', 'Lifestyle'],
  ['entertainment', 'Divertisment & gaming'],
  ['music', 'Muzică'],
  ['family', 'Familie'],
  ['sport', 'Sport & auto'],
  ['health & wellness', 'Sănătate'],
  ['business', 'Business & tech'],
  ['art', 'Artă & DIY'],
];
export const nicheLabel = (f) => NICHES.find(([id]) => id === f)?.[1] || f;

export const CHECKS = [
  ['active', 'Activitate'],
  ['authenticity', 'Autenticitate'],
  ['safety', 'Siguranța brandului'],
  ['disclosure', 'Marcarea reclamelor (ANPC)'],
];
export const DECISION_TONE = {
  Semnează: 'bg-success-container text-on-success-container',
  Propune: 'bg-success-container text-on-success-container',
  'Nu încă': 'bg-warning-container text-on-warning-container',
  Refuză: 'bg-error-container text-on-error-container',
  'În roster': 'bg-primary-container text-on-primary-container',
};
export const isRecommended = (c) => ['Semnează', 'Propune'].includes(c.recommendation?.decision);

export const FIELD =
  'h-10 w-full rounded-lg border border-outline bg-transparent px-3 text-body-md text-on-surface focus:border-primary focus-visible:outline-offset-0';

const full = new Intl.NumberFormat('ro-RO');
const short = new Intl.NumberFormat('ro-RO', { notation: 'compact', maximumFractionDigits: 1 });
export const num = (x) => (x == null ? '–' : full.format(x));
export const compact = (x) => (x == null ? '–' : x < 10000 ? full.format(x) : short.format(x));
export const pct = (x, digits = 1) => (x == null ? '–' : `${(x * 100).toLocaleString('ro-RO', { maximumFractionDigits: digits })}%`);
export const times = (x) => (x == null ? '–' : `×${x.toLocaleString('ro-RO', { maximumFractionDigits: 2 })}`);
export const score100 = (x) => (x == null ? '–' : Math.round(x * 100));
export const dateTime = (iso) => (iso ? new Date(iso).toLocaleString('ro-RO', { dateStyle: 'short', timeStyle: 'short' }) : '');
export const day = (iso) => (iso ? new Date(iso).toLocaleDateString('ro-RO', { day: 'numeric', month: 'short', year: 'numeric' }) : '–');
export const duration = (s) => {
  if (s == null) return '–';
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = String(Math.round(s % 60)).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`;
};
export const daysAgo = (n) => (n == null ? '–' : n === 0 ? 'azi' : n === 1 ? 'ieri' : `acum ${n}${n >= 20 ? ' de' : ''} zile`);
// The read stops at 50 uploads: at that pace the figure is a minimum.
export const cadence = (c) => {
  const x = c.growth?.cadence_per_month;
  return x == null ? '–' : `${x.toLocaleString('ro-RO')}${c.stats?.uploads_30d_capped ? '+' : ''}`;
};

/** A pasted link, @handle or channel id, as opposed to words to search for. */
export const isChannelRef = (text, platform = 'youtube') => (platform === 'instagram'
  ? /^(https?:\/\/)?(www\.|m\.)?instagram\.com\/\S/i.test(text) || /^@[A-Za-z0-9._]{1,30}$/.test(text)
  : isYoutubeRef(text));
const isYoutubeRef = (text) => /^(https?:\/\/)?(www\.|m\.)?(youtube\.com|youtu\.be)\//i.test(text) || /^@[\p{L}\p{N}._·-]{3,30}$/u.test(text) || /^UC[\w-]{22}$/.test(text);

export const trendOf = (ratio) => (ratio == null ? null : ratio >= 1.1 ? 'up' : ratio < 0.9 ? 'down' : 'flat');

/** Against the median of the channels of the same size read in the same search. */
export function versusTier(value, reference) {
  if (value == null || !reference) return null;
  const r = value / reference;
  return r >= 1.15 ? 'peste nivel' : r <= 0.85 ? 'sub nivel' : 'la nivel';
}

export const SORTS = {
  score: ['Scor', (c) => c.score],
  growth: ['Trend', (c) => c.growth?.ratio],
  views: ['Vizualizări tipice', (c) => c.performance?.views_median],
  vps: ['Vizualizări / abonați', (c) => c.performance?.views_per_sub],
  engagement: ['Engagement', (c) => c.performance?.engagement],
  subs: ['Abonați', (c) => c.subs],
  cadence: ['Încărcări / lună', (c) => c.growth?.cadence_per_month],
};
export const sortLabel = (key, p) => ({ vps: `Vizualizări / ${p.subsLow}`, subs: p.subs, cadence: `${capital(p.uploads)} / lună` })[key] || SORTS[key][0];

/** Channels without the figure go last, whichever way the list is sorted. */
export function sortChannels(list, { key, dir }) {
  const value = SORTS[key][1];
  const f = dir === 'asc' ? 1 : -1;
  return [...list].sort((a, b) => {
    const [x, y] = [value(a), value(b)];
    if (x == null || y == null) return (x == null) - (y == null);
    return f * (x - y);
  });
}

export const FILTERS = [
  ['recommended', 'Recomandați', isRecommended],
  ['growing', 'În creștere', (c) => trendOf(c.growth?.ratio) === 'up'],
  ['free', 'Fără agenție știută', (c) => !['competitor', 'wbt', 'possible'].includes(c.checks?.agency?.status)],
  ['contact', 'Cu email', (c) => Boolean(c.contacts?.email)],
  ['brands', 'Cu colaborări', (c) => (c.checks?.disclosure?.commercial || 0) > 0],
  ['long', 'Long-form', (c) => !isShortFormat(c)],
  ['shorts', 'Shorts', isShortFormat],
];

/** What the pipeline keeps from a card; the weekly read compares with `last_read`. */
export const prospectBody = (c) => ({
  snapshot: { name: c.name, handle: c.handle, avatar: c.avatar, recommendation: c.recommendation, score: c.score, read_at: c.read_at },
  last_read: {
    subs: c.subs, agency: c.checks?.agency?.status, unmarked: c.checks?.disclosure?.unmarked, growth: c.growth?.ratio, views_median: c.performance?.views_median,
    interactions_median: c.performance?.interactions_median,
    engagement: c.performance?.engagement, cadence: c.growth?.cadence_per_month, last_upload_days: c.growth?.last_upload_days,
  },
  // What puts the prospect on the graph's layer: the graph brands in their posts, and their own node when the graph has them.
  brand_ties: brandTies(c),
  graph_talent: c.graph_match?.talent_id || null,
});

/** The graph brands seen in the posts read, by year, as the conflict check and the graph layer take them. */
export const brandTies = (c) => (c.checks?.disclosure?.brand_years || []).map(({ brand_id, year, videos }) => ({ brand_id, year, videos })).slice(0, 30);

const csvColumns = (p) => [
  [p.one, (c) => c.name], ['link', (c) => c.url], ['recomandare (WBT)', (c) => c.recommendation?.decision], ['motiv', (c) => c.recommendation?.reason],
  ['scor (WBT)', (c) => score100(c.score)], [p.subsLow, (c) => c.subs], ['vizualizări tipice', (c) => c.performance?.views_median],
  ...(p.id === 'instagram' ? [['interacțiuni tipice', (c) => c.performance?.interactions_median]] : []), ['trend', (c) => c.growth?.ratio],
  [`vizualizări / ${p.subsLow}`, (c) => c.performance?.views_per_sub], ['engagement', (c) => c.performance?.engagement], [`${p.uploads} / lună`, (c) => c.growth?.cadence_per_month],
  ['format', (c) => c.format], ['agenție', (c) => c.checks?.agency?.label], ['branduri', (c) => (c.brands || []).map((b) => b.name).join(', ')],
  ['email', (c) => c.contacts?.email], ['instagram', (c) => c.contacts?.instagram], ['citit la', (c) => c.read_at],
];
export function toCsv(list, p = PLATFORMS.youtube) {
  const columns = csvColumns(p);
  const cell = (v) => {
    let s = String(v ?? '');
    if (typeof v === 'string' && /^[=+\-@\t\r]/.test(s)) s = `'${s}`; // a channel name must not run as a formula
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return [columns.map(([h]) => h), ...list.map((c) => columns.map(([, get]) => get(c)))].map((r) => r.map(cell).join(',')).join('\r\n');
}
export function downloadCsv(list, p = PLATFORMS.youtube) {
  const url = URL.createObjectURL(new Blob(['﻿', toCsv(list, p)], { type: 'text/csv;charset=utf-8' }));
  Object.assign(document.createElement('a'), { href: url, download: `radar-${p.id}-${new Date().toISOString().slice(0, 10)}.csv` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Recent searches: only what was asked, never what was read.
const recentKey = (p) => (p.id === 'youtube' ? 'wbt.radar.recent' : `wbt.radar.recent.${p.id}`);
export function readRecent(p = PLATFORMS.youtube) {
  try {
    const list = JSON.parse(localStorage.getItem(recentKey(p)) || '[]');
    return Array.isArray(list) ? list.filter((r) => r?.params) : [];
  } catch {
    return [];
  }
}
export function addRecent(params, n, p = PLATFORMS.youtube) {
  const key = JSON.stringify(params);
  const list = [{ params, n, at: new Date().toISOString() }, ...readRecent(p).filter((r) => JSON.stringify(r.params) !== key)].slice(0, 6);
  try {
    localStorage.setItem(recentKey(p), JSON.stringify(list));
  } catch {
    /* private window: the list lives until reload */
  }
  return list;
}
export function describeSearch(p) {
  const bits = [p.query && `„${p.query}”`, p.category && nicheLabel(p.category), p.like && `ca ${p.like}`, p.tier && TIER_LABELS[p.tier], p.brand && `pentru ${p.brand}`].filter(Boolean);
  return bits.join(' · ') || 'Toate nișele';
}
