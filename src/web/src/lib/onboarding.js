// The guided setup a client sees on their first visit: what it asks, and how
// the answers become a search-profile patch (`PUT /api/agent/profile`).

import { formatEur } from './format.js';
import { METRO_CITIES } from './places.js';

export const STEPS = ['persona', 'location', 'budget', 'musts', 'finance', 'done'];
export const QUESTION_COUNT = STEPS.length - 1;

export const PERSONAS = [
  { value: 'prima_locuinta', title: 'Prima mea casă', desc: 'Vreau să nu greșesc la primul apartament.' },
  { value: 'mai_mare', title: 'Mă mut în ceva mai mare', desc: 'Mai mult spațiu, altă zonă, altă etapă.' },
  { value: 'investitie', title: 'Investiție', desc: 'Cumpăr ca să închiriez sau să revând.' },
  { value: 'profesionist', title: 'Lucrez în imobiliare', desc: 'Agent, consultant sau evaluator.' },
];

export const ROOMS = [
  { value: 1, label: 'Garsonieră' },
  { value: 2, label: '2 camere' },
  { value: 3, label: '3 camere' },
  { value: 4, label: '4+ camere' },
];

export const BUDGET_MIN = 30000;
export const BUDGET_MAX = 500000;
export const BUDGET_STEP = 5000;
export const DEFAULT_BUDGET = 150000;

export const FINANTARE = [
  { value: 'credit', label: 'Credit ipotecar' },
  { value: 'mixt', label: 'Credit + economii' },
  { value: 'cash', label: 'Cash / economii' },
  { value: 'nestiut', label: 'Încă nu știu' },
];

export const ORIZONT = [
  { value: '3_luni', label: 'În 3 luni' },
  { value: '6_luni', label: 'În 3–6 luni' },
  { value: '12_luni', label: 'În acest an' },
  { value: 'explorez', label: 'Doar explorez' },
];

const inList = (field, value) => ({
  has: (p) => (p[field] || []).includes(value),
  set: (on, p) => ({
    [field]: on ? [...new Set([...(p[field] || []), value])] : (p[field] || []).filter((x) => x !== value),
  }),
});

// Deal-breakers, each one filter of the profile. `has` reads it from a profile,
// `set` writes it; a filter the client did not touch is left as it was.
export const MUSTS = [
  { id: 'seismic', label: 'Fără risc seismic', has: (p) => p.fara_risc_seismic !== false, set: (on) => ({ fara_risc_seismic: on }) },
  {
    id: 'metrou',
    label: 'Metrou la ≤ 10 min',
    metroOnly: true,
    has: (p) => Boolean(p.distanta_metrou_max_m),
    set: (on) => ({ distanta_metrou_max_m: on ? 800 : null }),
  },
  { id: 'parter', label: 'Nu la parter', has: (p) => Boolean(p.exclude_parter), set: (on) => ({ exclude_parter: on }) },
  {
    id: 'ultimul',
    label: 'Nu la ultimul etaj',
    has: (p) => Boolean(p.exclude_ultimul_etaj),
    set: (on) => ({ exclude_ultimul_etaj: on }),
  },
  {
    id: 'nou',
    label: 'Bloc după 2000',
    has: (p) => (p.an_constructie_min || 0) >= 2000,
    set: (on) => ({ an_constructie_min: on ? 2000 : null }),
  },
  {
    id: 'decomandat',
    label: 'Decomandat',
    has: (p) => p.compartimentare === 'decomandat',
    set: (on) => ({ compartimentare: on ? 'decomandat' : null }),
  },
  { id: 'parcare', label: 'Loc de parcare', ...inList('dotari', 'parcare') },
  { id: 'centrala', label: 'Centrală proprie', ...inList('incalzire', 'centrala_proprie') },
  {
    id: 'proprietar',
    label: 'Direct de la proprietar',
    has: (p) => p.tip_vanzator === 'proprietar',
    set: (on) => ({ tip_vanzator: on ? 'proprietar' : 'oricare' }),
  },
  { id: 'comision', label: 'Fără comision', has: (p) => Boolean(p.comision_zero), set: (on) => ({ comision_zero: on }) },
];

export const mustsFor = (city) => MUSTS.filter((m) => !m.metroOnly || METRO_CITIES.includes(city));

export const clampBudget = (value) =>
  Math.min(BUDGET_MAX, Math.max(BUDGET_MIN, Math.round((Number(value) || DEFAULT_BUDGET) / BUDGET_STEP) * BUDGET_STEP));

/** The answers so far, starting from what the profile already holds. */
export function initialDraft(profile) {
  const p = profile || {};
  return {
    persona: p.persona || null,
    oras: p.oras || 'București',
    zones: [...(p.zone_preferate || [])],
    rooms: [...(p.camere || [])],
    budget: p.pret_max_eur || null, // null: no fixed budget yet
    budgetTouched: false,
    musts: MUSTS.filter((m) => m.has(p)).map((m) => m.id),
    finantare: p.finantare || null,
    orizont: p.orizont || null,
  };
}

/** Whether the client answered anything on a step; the button says "Continuă" or "Sari peste". */
export function stepAnswered(step, draft) {
  switch (step) {
    case 'persona':
      return Boolean(draft.persona);
    case 'location':
      return Boolean(draft.oras) || draft.zones.length > 0;
    case 'budget':
      return draft.rooms.length > 0 || draft.budget !== null;
    case 'musts':
      return draft.musts.length > 0;
    case 'finance':
      return Boolean(draft.finantare || draft.orizont);
    default:
      return true;
  }
}

const sameList = (a = [], b = []) => a.length === b.length && a.every((x, i) => x === b[i]);

/** The profile patch the answers make: only what changed, plus the completion stamp. */
export function buildOnboardingPatch(draft, profile, now = new Date()) {
  const p = profile || {};
  const patch = { enabled: true, onboarding_completed_at: now.toISOString() };
  for (const key of ['persona', 'finantare', 'orizont', 'oras']) {
    if (draft[key] && draft[key] !== p[key]) patch[key] = draft[key];
  }
  if (!sameList(draft.zones, p.zone_preferate)) patch.zone_preferate = draft.zones;
  const rooms = [...draft.rooms].sort((a, b) => a - b);
  if (!sameList(rooms, p.camere)) patch.camere = rooms;
  if (draft.budgetTouched && draft.budget !== (p.pret_max_eur ?? null)) patch.pret_max_eur = draft.budget;

  const offered = mustsFor(draft.oras);
  for (const must of offered) {
    const on = draft.musts.includes(must.id);
    if (on !== must.has(p)) Object.assign(patch, must.set(on, { ...p, ...patch }));
  }
  return patch;
}

/** The first message sent for the client once the setup is done. */
export function firstSearchPrompt(draft) {
  const ask =
    'Caută acum apartamentele care se potrivesc profilului meu de căutare salvat și arată-mi cele mai bune 5 opțiuni, cu linkul anunțului pentru fiecare.';
  return draft.persona === 'investitie' ? `${ask} Pentru fiecare, estimează randamentul brut din chirie.` : ask;
}

function roomsLabel(rooms) {
  const sorted = [...rooms].sort((a, b) => a - b);
  if (sorted.length === 0) return null;
  if (sorted.length === 1) return ROOMS.find((r) => r.value === sorted[0])?.label || `${sorted[0]} camere`;
  const last = sorted[sorted.length - 1];
  return `${sorted[0] === 1 ? 'Garsonieră' : sorted[0]}–${last === 4 ? '4+' : last} camere`;
}

/** Short tags summing up the answers, for the closing screen. */
export function summaryTags(draft) {
  const tags = [];
  const persona = PERSONAS.find((x) => x.value === draft.persona);
  if (persona) tags.push(persona.title);
  if (draft.oras) tags.push(draft.oras);
  if (draft.zones.length) {
    const shown = draft.zones.slice(0, 3).join(', ');
    tags.push(draft.zones.length > 3 ? `${shown} +${draft.zones.length - 3}` : shown);
  }
  const rooms = roomsLabel(draft.rooms);
  if (rooms) tags.push(rooms);
  if (draft.budget) tags.push(`până la ${formatEur(draft.budget)}`);
  for (const must of mustsFor(draft.oras)) if (draft.musts.includes(must.id)) tags.push(must.label);
  const fin = FINANTARE.find((x) => x.value === draft.finantare);
  if (fin) tags.push(fin.label);
  const when = ORIZONT.find((x) => x.value === draft.orizont);
  if (when) tags.push(when.label);
  return tags;
}
