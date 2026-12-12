const eur = new Intl.NumberFormat('ro-RO', { maximumFractionDigits: 0 });

const toNumber = (value) => {
  if (value === null || value === undefined || value === '') return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
};

export function formatEur(value) {
  const n = toNumber(value);
  return n && n > 0 ? `${eur.format(n)} €` : null;
}

const area = new Intl.NumberFormat('ro-RO', { maximumFractionDigits: 2 });

/** Usable surface in Romanian notation ("71,79 m²"); sources send numbers or strings. */
export function formatArea(value) {
  const n = toNumber(value);
  return n && n > 0 ? `${area.format(n)} m²` : null;
}

export function pricePerSqm(item) {
  const explicit = toNumber(item.price_per_sqm);
  if (explicit && explicit > 0) return `${eur.format(Math.round(explicit))} €/m²`;
  const price = toNumber(item.price_eur);
  const sqm = toNumber(item.usable_sqm ?? item.surface_sqm);
  if (price && sqm && sqm > 0) return `${eur.format(Math.round(price / sqm))} €/m²`;
  return null;
}

/** Floors follow the engine convention: parter 0, demisol -1, mansardă 99. */
export function floorLabel(floor, floorsTotal) {
  const n = toNumber(floor);
  if (n === null) return typeof floor === 'string' && floor.trim() ? `Et. ${floor.trim()}` : null;
  let label;
  if (n === 0) label = 'Parter';
  else if (n === -1) label = 'Demisol';
  else if (n === 99) label = 'Mansardă';
  else label = `Et. ${n}`;
  const total = toNumber(floorsTotal);
  return total && n !== 99 ? `${label}/${total}` : label;
}

/** Walking distance in metres as "518 m" or "1,2 km". */
export function formatDistance(metres) {
  const n = toNumber(metres);
  if (!n || n <= 0) return null;
  return n >= 1000 ? `${(n / 1000).toLocaleString('ro-RO', { maximumFractionDigits: 1 })} km` : `${Math.round(n)} m`;
}

/** "1 zi", "5 zile", "180 de zile": Romanian takes "de" from 20 on, except 101–119 and the like. */
export function daysLabel(days) {
  const n = toNumber(days);
  if (n === null || n < 0) return null;
  const d = Math.round(n);
  if (d === 1) return '1 zi';
  const rest = d % 100;
  return d >= 20 && (rest === 0 || rest >= 20) ? `${d} de zile` : `${d} zile`;
}

const SELLERS = {
  agency: 'Agenție',
  individual: 'Proprietar',
  proprietar: 'Proprietar',
  developer: 'Dezvoltator',
};

export function sellerLabel(type) {
  return SELLERS[String(type || '').toLowerCase()] || null;
}

export function hostLabel(url) {
  try {
    const host = new URL(url).hostname.replace(/^www\./, '');
    const known = {
      'imobiliare.ro': 'Imobiliare.ro',
      'imoradar24.ro': 'ImoRadar24',
      'imo360.ro': 'IMO360',
      'anuntul.ro': 'Anunțul.ro',
      'storia.ro': 'Storia',
      'olx.ro': 'OLX',
      'publi24.ro': 'Publi24',
      'drive.google.com': 'Google Drive',
      'docs.google.com': 'Google Docs',
      'storage.googleapis.com': 'Cloud Storage',
    };
    return known[host] || host;
  } catch {
    return null;
  }
}

export function formatDuration(ms) {
  const n = toNumber(ms);
  if (n === null) return null;
  if (n < 1000) return `${Math.max(1, Math.round(n))} ms`;
  const s = n / 1000;
  if (s < 60) return `${s.toLocaleString('ro-RO', { maximumFractionDigits: 1 })} s`;
  const m = Math.floor(s / 60);
  return `${m} min ${Math.round(s - m * 60)} s`;
}

const DAY = 24 * 60 * 60 * 1000;

/** Groups sessions (already sorted newest first) into Gemini-style date buckets. */
export function groupSessionsByDate(sessions, now = new Date()) {
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const buckets = [
    { label: 'Astăzi', from: startOfToday },
    { label: 'Ieri', from: startOfToday - DAY },
    { label: 'Ultimele 7 zile', from: startOfToday - 7 * DAY },
    { label: 'Ultimele 30 de zile', from: startOfToday - 30 * DAY },
    { label: 'Mai vechi', from: -Infinity },
  ];
  const groups = new Map();
  for (const sess of sessions) {
    const t = Date.parse(sess.updated_at || sess.created_at || '');
    const bucket = Number.isNaN(t) ? buckets[buckets.length - 1] : buckets.find((b) => t >= b.from);
    if (!groups.has(bucket.label)) groups.set(bucket.label, []);
    groups.get(bucket.label).push(sess);
  }
  return buckets.filter((b) => groups.has(b.label)).map((b) => ({ label: b.label, items: groups.get(b.label) }));
}

export function initials(nameOrEmail) {
  const s = String(nameOrEmail || '').trim();
  if (!s) return '?';
  const base = s.includes('@') ? s.split('@')[0] : s;
  const parts = base.split(/[\s._-]+/).filter(Boolean);
  const letters = parts.length > 1 ? parts[0][0] + parts[1][0] : base.slice(0, 1);
  return letters.toUpperCase();
}

export function firstName(nameOrEmail) {
  const s = String(nameOrEmail || '').trim();
  if (!s) return '';
  const base = s.includes('@') ? s.split('@')[0] : s;
  const first = base.split(/[\s._-]+/).filter(Boolean)[0] || '';
  return first ? first[0].toUpperCase() + first.slice(1) : '';
}

export function formatBytes(bytes) {
  const n = toNumber(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${Math.round(n / 1024)} KB`;
  return `${(n / (1024 * 1024)).toLocaleString('ro-RO', { maximumFractionDigits: 1 })} MB`;
}
