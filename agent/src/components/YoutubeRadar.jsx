import React, { memo, useEffect, useRef, useState } from 'react';
import {
  BellRing,
  ChevronDown,
  Download,
  ExternalLink,
  MessageSquarePlus,
  RefreshCw,
  Search,
  ShieldAlert,
  TrendingUp,
  UserRound,
  Workflow,
} from 'lucide-react';
import {
  PROSPECTS_CSV_URL,
  fetchProspects,
  fetchRadarChanges,
  fetchRadarMeta,
  fetchRosterAudit,
  runRadarWeekly,
  saveProspect,
  searchRadar,
} from '../lib/api.js';
import { Button, EmptyState, Spinner, cx } from './ui.jsx';

const VIEWS = [
  { id: 'search', label: 'Caută', icon: Search },
  { id: 'roster', label: 'Rosterul nostru', icon: ShieldAlert },
  { id: 'changes', label: 'Ce s-a schimbat', icon: BellRing },
  { id: 'pipeline', label: 'Pipeline', icon: Workflow },
];
const TIER_LABELS = { emergent: 'Emergent (1k–20k)', mid: 'Mid (20k–200k)', mare: 'Mare (200k+)' };
const CHECKS = [
  ['active', 'Activitate'],
  ['authenticity', 'Autenticitate'],
  ['safety', 'Siguranța brandului'],
  ['disclosure', 'Marcarea reclamelor (ANPC)'],
];
const DOT = {
  green: 'bg-success',
  yellow: 'bg-on-warning-container',
  red: 'bg-error',
  unknown: 'bg-outline-variant',
};
const DECISION_TONE = {
  Semnează: 'bg-success-container text-on-success-container',
  Propune: 'bg-success-container text-on-success-container',
  'Nu încă': 'bg-warning-container text-on-warning-container',
  Refuză: 'bg-error-container text-on-error-container',
};
const FIELD =
  'h-10 w-full rounded-lg border border-outline bg-transparent px-3 text-body-md text-on-surface focus:border-primary focus-visible:outline-offset-0';

const nf = new Intl.NumberFormat('ro-RO');
const pct = (x, digits = 1) => (x == null ? '–' : `${(x * 100).toLocaleString('ro-RO', { maximumFractionDigits: digits })}%`);
const date = (iso) => (iso ? new Date(iso).toLocaleString('ro-RO', { dateStyle: 'short', timeStyle: 'short' }) : '');

function Tag({ tone, tooltip, children }) {
  return (
    <li
      data-tooltip={tooltip}
      className={cx('inline-flex h-5 items-center gap-1 rounded-md px-1.5 text-label-sm', tone || 'bg-surface-container-high text-on-surface-variant')}
    >
      {children}
    </li>
  );
}

function Segmented({ label, value, options, onChange }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex rounded-full border border-outline p-0.5">
      {options.map((o) => (
        <button
          key={o.id}
          type="button"
          role="radio"
          aria-checked={value === o.id}
          onClick={() => onChange(o.id)}
          className={cx(
            'h-8 rounded-full px-3 text-label-lg transition-colors',
            value === o.id ? 'bg-secondary-container text-on-secondary-container' : 'text-on-surface-variant hover:bg-on-surface/8'
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

/** One channel, in the card structure of the chat's result cards. */
export const RadarCard = memo(function RadarCard({ c, statuses, onSave, onAsk, highlighted }) {
  const [busy, setBusy] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    if (highlighted) ref.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
  }, [highlighted]);
  const rec = c.recommendation || {};
  const g = c.growth || {};
  const perf = c.performance || {};
  const agency = c.checks?.agency || {};
  const save = async (status) => {
    setBusy(true);
    try {
      await onSave(c, status);
    } finally {
      setBusy(false);
    }
  };
  return (
    <article
      ref={ref}
      data-channel={c.channel_id}
      className={cx(
        'group flex gap-3 rounded-2xl border bg-surface p-2 transition-colors duration-200 ease-standard hover:border-outline hover:bg-surface-container-lowest',
        highlighted ? 'border-primary' : 'border-outline-variant/70'
      )}
    >
      <a href={c.url} target="_blank" rel="noopener noreferrer" tabIndex={-1} aria-hidden="true"
        className="relative h-14 w-14 shrink-0 overflow-hidden rounded-full bg-surface-container-high">
        {c.avatar ? (
          <img src={c.avatar} alt="" width={56} height={56} loading="lazy" referrerPolicy="no-referrer" className="h-full w-full object-cover" />
        ) : (
          <UserRound aria-hidden="true" className="absolute left-1/2 top-1/2 h-6 w-6 -translate-x-1/2 -translate-y-1/2 text-on-surface-variant/60" />
        )}
      </a>
      <div className="flex min-w-0 flex-1 flex-col gap-1 py-0.5 pr-0.5">
        <div className="flex items-start gap-2">
          <h4 className="min-w-0 flex-1 truncate text-body-md font-medium text-on-surface" data-tooltip={c.name}>
            <a href={c.url} target="_blank" rel="noopener noreferrer" className="hover:text-primary hover:underline">
              {c.name}
            </a>
          </h4>
          {rec.decision && (
            <span data-tooltip={rec.reason} className={cx('shrink-0 rounded-md px-1.5 text-label-md', DECISION_TONE[rec.decision])}>
              {rec.decision}
            </span>
          )}
        </div>
        <ul role="list" aria-label="Canal" className="flex flex-wrap items-center text-body-sm text-on-surface-variant">
          {[c.handle, c.subs != null ? `${nf.format(c.subs)} abonați` : 'abonați ascunși', c.tier, c.format].filter(Boolean).map((x) => (
            <li key={x} className="whitespace-nowrap [&:not(:last-child)]:after:mx-1.5 [&:not(:last-child)]:after:text-outline [&:not(:last-child)]:after:content-['·']">
              {x}
            </li>
          ))}
        </ul>
        <ul role="list" aria-label="Verificări obligatorii" className="flex flex-wrap items-center gap-x-3 gap-y-1 text-body-sm text-on-surface">
          {CHECKS.map(([k, label]) => {
            const ch = c.checks?.[k] || { status: 'unknown', label: 'Neverificat' };
            return (
              <li key={k} className="inline-flex items-center gap-1" data-tooltip={`${label}: ${ch.label}`}>
                <span aria-hidden="true" className={cx('h-2 w-2 rounded-full', DOT[ch.status] || DOT.unknown)} />
                <span className="sr-only">{`${label}: ${ch.label}`}</span>
                <span aria-hidden="true" className="text-on-surface-variant">{label.split(' ')[0]}</span>
              </li>
            );
          })}
        </ul>
        <ul role="list" aria-label="Semnale" className="flex flex-wrap items-center gap-1">
          {g.ratio != null && (
            <Tag tone={g.ratio >= 1.1 ? 'bg-success-container text-on-success-container' : undefined}
              tooltip="Mediana vizualizărilor pe ultimele 10 încărcări față de cele 10 dinainte (calculat de WBT)">
              <TrendingUp aria-hidden="true" className="h-3 w-3" />×{g.ratio.toLocaleString('ro-RO')}
            </Tag>
          )}
          <Tag tooltip="Vizualizări medii raportate la abonați (calculat de WBT)">{pct(perf.views_per_sub, 0)} din abonați</Tag>
          <Tag tooltip="(Like-uri + comentarii) / vizualizări, mediana (calculat de WBT)">engagement {pct(perf.engagement)}</Tag>
          <Tag tooltip="Încărcări pe lună, ultimele 90 de zile">{g.cadence_per_month ?? '–'}/lună</Tag>
          <Tag tone={agency.status === 'competitor' ? 'bg-warning-container text-on-warning-container' : undefined} tooltip="Statut de agenție în datele noastre">
            {agency.label}
          </Tag>
          {c.pipeline && <Tag tone="bg-primary-container text-on-primary-container">În pipeline: {c.pipeline.status}</Tag>}
        </ul>
        {(c.brands?.length > 0 || c.conflict?.length > 0) && (
          <p className="text-body-sm text-on-surface-variant">
            {c.brands?.length > 0 && <>A lucrat cu {c.brands.map((b) => b.name).join(', ')}</>}
            {c.conflict?.length > 0 && <span className="text-error"> · conflict: {c.conflict.map((b) => b.brand).join(', ')}</span>}
          </p>
        )}
        <details className="group/d text-body-sm text-on-surface-variant">
          <summary className="inline-flex cursor-pointer list-none items-center gap-1 text-label-md text-primary [&::-webkit-details-marker]:hidden">
            <ChevronDown aria-hidden="true" className="h-3.5 w-3.5 transition-transform group-open/d:rotate-180" />
            Scor {c.score != null ? c.score.toLocaleString('ro-RO', { maximumFractionDigits: 2 }) : '–'} · de ce
          </summary>
          <div className="mt-1.5 space-y-2">
            <p>{rec.reason}</p>
            <ul role="list" className="space-y-1">
              {(c.score_parts || []).map((p) => (
                <li key={p.key} className="flex items-center gap-2">
                  <span className="w-36 shrink-0">{p.label}</span>
                  <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-container-high">
                    <span className="block h-full rounded-full bg-primary" style={{ width: `${Math.round((p.value || 0) * 100)}%` }} />
                  </span>
                  <span className="w-16 shrink-0 text-right tabular-nums">{p.value == null ? 'lipsă' : `${Math.round(p.value * 100)} · ${Math.round(p.weight * 100)}%`}</span>
                </li>
              ))}
            </ul>
            {CHECKS.concat([['agency', 'Agenție']]).map(([k, label]) => {
              const ev = c.checks?.[k]?.evidence || [];
              return ev.length ? (
                <div key={k}>
                  <p className="text-label-md text-on-surface">{label}: {c.checks[k].label}</p>
                  <ul className="list-disc pl-4">{ev.map((e) => <li key={e}>{e}</li>)}</ul>
                </div>
              ) : null;
            })}
            {c.roster?.label && <p>{c.roster.label}{c.roster.competes_with?.length ? ` · concurează cu ${c.roster.competes_with.map((x) => x.name).join(', ')}` : ''}</p>}
            {c.sources?.length > 0 && <p>Găsit prin: {c.sources.join(' · ')}</p>}
            {c.graph_match && <p>În graf: {c.graph_match.name} (după {c.graph_match.how})</p>}
            {Object.values(c.contacts || {}).some(Boolean) && (
              <p>Contact public: {[c.contacts.email, c.contacts.instagram && `Instagram @${c.contacts.instagram}`, c.contacts.tiktok && `TikTok @${c.contacts.tiktok}`, c.contacts.website].filter(Boolean).join(' · ')}</p>
            )}
            {c.missing?.length > 0 && <p>Lipsește: {c.missing.join('; ')}. Încredere {c.confidence}.</p>}
            <p className="text-label-sm">Citit la {date(c.read_at)} · calculat de WBT, nu de YouTube</p>
          </div>
        </details>
        <div className="mt-auto flex flex-wrap items-center gap-1 pt-0.5">
          <button type="button" disabled={busy} onClick={() => save('de urmărit')}
            className="inline-flex h-7 items-center gap-1 rounded-full bg-secondary-container px-2.5 text-label-md text-on-secondary-container transition-shadow hover:shadow-elevation-1 disabled:opacity-60">
            <BellRing aria-hidden="true" className="h-3.5 w-3.5" />
            Urmărește
          </button>
          <label className="inline-flex items-center">
            <span className="sr-only">Mută „{c.name}” în pipeline</span>
            <select value="" disabled={busy} onChange={(e) => e.target.value && save(e.target.value)}
              className="h-7 rounded-full border border-outline-variant bg-transparent px-2 text-label-md text-on-surface">
              <option value="">Mută în pipeline…</option>
              {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <div className="ml-auto flex items-center gap-0.5">
            <button type="button" onClick={() => onAsk(c)} data-tooltip="Întreabă agentul despre canal" aria-label={`Întreabă agentul despre „${c.name}”`}
              className="inline-flex h-7 w-7 items-center justify-center rounded-full text-primary transition-colors hover:bg-primary/10">
              <MessageSquarePlus aria-hidden="true" className="h-3.5 w-3.5" />
            </button>
            <a href={c.url} target="_blank" rel="noopener noreferrer" data-tooltip="Deschide canalul pe YouTube" aria-label={`Deschide „${c.name}” pe YouTube`}
              className="inline-flex h-7 w-7 items-center justify-center rounded-full text-primary transition-colors hover:bg-primary/10">
              <ExternalLink aria-hidden="true" className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>
      </div>
    </article>
  );
});

function useAsync() {
  const [state, setState] = useState({ busy: false, error: '' });
  const run = async (fn) => {
    setState({ busy: true, error: '' });
    try {
      const out = await fn();
      setState({ busy: false, error: '' });
      return out;
    } catch (err) {
      setState({ busy: false, error: err.message || String(err) });
      return null;
    }
  };
  return [state, run];
}

function Notice({ children }) {
  return <p className="rounded-xl bg-surface-container px-3 py-2 text-body-sm text-on-surface-variant">{children}</p>;
}

function ErrorLine({ error }) {
  return error ? <p role="alert" className="rounded-xl bg-error-container px-3 py-2 text-body-sm text-on-error-container">{error}</p> : null;
}

/**
 * The "Radar YouTube" tab. `agentResult` is the radar result of the agent's last turn; `focusChannel`
 * scrolls to one card. `onAsk(text)` puts a question in the composer.
 */
export function YoutubeRadar({ agentResult, focusChannel, onAsk, onNotify }) {
  const [view, setView] = useState('search');
  const [meta, setMeta] = useState(null);
  const [form, setForm] = useState({ mode: 'recruit', category: '', query: '', like: '', tier: '', brand: '', source: 'both' });
  const [result, setResult] = useState(null);
  const [fromAgent, setFromAgent] = useState(false);
  const [search, runSearch] = useAsync();
  const abortRef = useRef(null);

  useEffect(() => {
    fetchRadarMeta().then(setMeta).catch(() => setMeta({ statuses: [], categories: [], tiers: [] }));
    return () => abortRef.current?.abort();
  }, []);
  useEffect(() => {
    if (agentResult) {
      setResult(agentResult);
      setFromAgent(true);
      setView('search');
    }
  }, [agentResult]);
  useEffect(() => {
    if (focusChannel) setView('search');
  }, [focusChannel]);

  const statuses = meta?.statuses || [];
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e?.target ? e.target.value : e }));

  const submit = async (e) => {
    e.preventDefault();
    abortRef.current?.abort();
    abortRef.current = new AbortController();
    const params = { ...form, brand: form.mode === 'casting' ? form.brand : '' };
    const res = await runSearch(() => searchRadar(params, { signal: abortRef.current.signal }));
    if (res) {
      setResult(res);
      setFromAgent(false);
      setMeta((m) => (m ? { ...m, units_today: res.units_today } : m));
    }
  };

  const onSave = async (c, status) => {
    const p = await saveProspect(c.channel_id, {
      status,
      mode: result?.mode,
      snapshot: { name: c.name, handle: c.handle, avatar: c.avatar, recommendation: c.recommendation, score: c.score, read_at: c.read_at },
    });
    setResult((r) => r && { ...r, candidates: r.candidates.map((x) => (x.channel_id === c.channel_id ? { ...x, pipeline: { status: p.status, notes: p.notes.length } } : x)) });
    onNotify?.(`„${c.name}” e acum „${p.status}” în pipeline.`);
  };
  const ask = (c) =>
    onAsk?.(`Despre canalul YouTube ${c.name} (youtube:${c.channel_id}): `);

  return (
    <section aria-label="Radar YouTube" className="flex h-full min-h-0 flex-col bg-surface">
      <nav aria-label="Vederi Radar" className="flex shrink-0 gap-1 overflow-x-auto border-b border-outline-variant/60 px-3 py-2">
        {VIEWS.map((v) => (
          <button key={v.id} type="button" aria-current={view === v.id ? 'page' : undefined} onClick={() => setView(v.id)}
            className={cx('inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-3 text-label-lg transition-colors',
              view === v.id ? 'bg-secondary-container text-on-secondary-container' : 'text-on-surface-variant hover:bg-on-surface/8')}>
            <v.icon aria-hidden="true" className="h-4 w-4" />
            {v.label}
          </button>
        ))}
      </nav>

      <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-4 py-3">
        {meta && meta.key_configured === false && <Notice>Lipsește YOUTUBE_API_KEY în .env: Radarul nu poate citi canale.</Notice>}

        {view === 'search' && (
          <div className="space-y-3">
            <form onSubmit={submit} className="space-y-2.5" aria-busy={search.busy || undefined}>
              <div className="flex flex-wrap items-center gap-2">
                <Segmented label="Scop" value={form.mode} onChange={set('mode')}
                  options={[{ id: 'recruit', label: 'Recrutare' }, { id: 'casting', label: 'Casting' }]} />
                <span className="ml-auto text-label-md tabular-nums text-on-surface-variant" data-tooltip="Unități YouTube API folosite azi din bugetul zilnic">
                  {meta ? `${nf.format(meta.units_today || 0)} / ${nf.format(meta.units_budget || 0)} unități azi` : ''}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <label className="block">
                  <span className="mb-1 block text-body-sm text-on-surface-variant">Categorie</span>
                  <select value={form.category} onChange={set('category')} className={FIELD}>
                    <option value="">Din brief / oricare</option>
                    {(meta?.categories || []).map((x) => <option key={x}>{x}</option>)}
                  </select>
                </label>
                <label className="block">
                  <span className="mb-1 block text-body-sm text-on-surface-variant">Nivel</span>
                  <select value={form.tier} onChange={set('tier')} className={FIELD}>
                    <option value="">Toate</option>
                    {(meta?.tiers || []).map((x) => <option key={x} value={x}>{TIER_LABELS[x] || x}</option>)}
                  </select>
                </label>
                <label className="block">
                  <span className="mb-1 block text-body-sm text-on-surface-variant">Cuvinte cheie</span>
                  <input value={form.query} maxLength={80} onChange={set('query')} placeholder="ex. rețete de post" className={FIELD} />
                </label>
                <label className="block">
                  <span className="mb-1 block text-body-sm text-on-surface-variant">Ca talentul…</span>
                  <input value={form.like} maxLength={80} onChange={set('like')} placeholder="talent WBT cu canal" className={FIELD} />
                </label>
                {form.mode === 'casting' && (
                  <label className="col-span-2 block">
                    <span className="mb-1 block text-body-sm text-on-surface-variant">Brand (pentru conflicte)</span>
                    <input value={form.brand} maxLength={80} onChange={set('brand')} placeholder="din brief, dacă lipsește" className={FIELD} />
                  </label>
                )}
              </div>
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-2 text-body-sm text-on-surface-variant">
                  Surse
                  <select value={form.source} onChange={set('source')} className="h-8 rounded-lg border border-outline bg-transparent px-2 text-body-sm text-on-surface">
                    <option value="both">Căutare + graf</option>
                    <option value="search">Doar căutare</option>
                    <option value="graph">Doar colaborări din graf</option>
                  </select>
                </label>
                <Button type="submit" icon={Search} className="ml-auto" disabled={search.busy}>
                  {search.busy ? 'Caută…' : 'Caută'}
                </Button>
              </div>
            </form>
            <ErrorLine error={search.error} />
            {search.busy && (
              <p role="status" className="flex items-center gap-2 text-body-sm text-on-surface-variant">
                <Spinner className="h-4 w-4 text-primary" /> Citesc canalele pe YouTube. O căutare nouă durează până la două minute.
              </p>
            )}
            {result && !search.busy && (
              <div className="space-y-2">
                <p className="text-body-sm text-on-surface-variant">
                  {fromAgent ? 'Găsite de agent' : 'Rezultate'} · {result.candidates.length} din {result.n_read} canale citite
                  {result.like ? ` · ca ${result.like.name}` : ''}
                  {result.brand ? ` · brand ${result.brand.name}` : ''} · citit la {date(result.read_at)}
                </p>
                {result.candidates.length === 0 ? (
                  <EmptyState icon={Search} title="Niciun canal potrivit">Încearcă alt nivel, alte cuvinte cheie sau „Căutare + graf”.</EmptyState>
                ) : (
                  result.candidates.map((c) => (
                    <RadarCard key={c.channel_id} c={c} statuses={statuses} onSave={onSave} onAsk={ask} highlighted={focusChannel === c.channel_id} />
                  ))
                )}
                <p className="text-label-sm text-on-surface-variant">{result.disclaimer}</p>
              </div>
            )}
            {!result && !search.busy && (
              <EmptyState icon={Search} title="Creatori români în creștere">
                Caută după categorie, cuvinte cheie sau „ca talentul…”. Talentele WBT nu apar; cele de la alte agenții sunt marcate.
              </EmptyState>
            )}
          </div>
        )}

        {view === 'roster' && <RosterAudit onAsk={onAsk} />}
        {view === 'changes' && <Changes />}
        {view === 'pipeline' && <Pipeline statuses={statuses} />}
      </div>
    </section>
  );
}

function RosterAudit({ onAsk }) {
  const [data, setData] = useState(null);
  const [state, run] = useAsync();
  const load = async () => {
    const res = await run(() => fetchRosterAudit());
    if (res) setData(res);
  };
  const TONE = { red: 'bg-error-container text-on-error-container', yellow: 'bg-warning-container text-on-warning-container', green: 'bg-success-container text-on-success-container' };
  return (
    <div className="space-y-3">
      <Notice>
        Verifică marcarea colaborărilor pe canalele YouTube ale talentelor WBT (ANPC: #publicitate, #ad, „produs oferit de”). Uz intern.
        „Posibil nemarcat”: API-ul public nu arată eticheta YouTube „Include promovare plătită”.
      </Notice>
      <Button variant="tonal" icon={state.busy ? undefined : ShieldAlert} onClick={load} disabled={state.busy}>
        {state.busy ? 'Verific rosterul…' : data ? 'Verifică din nou' : 'Verifică rosterul'}
      </Button>
      <ErrorLine error={state.error} />
      {data && (
        <>
          <p className="text-body-sm text-on-surface-variant">
            {data.n_channels} canale · {data.with_collabs} cu colaborări · {data.unmarked} din {data.collab_videos} colaborări posibil nemarcate ·{' '}
            {data.red} pe roșu, {data.yellow} pe galben · citit la {date(data.read_at)}
          </p>
          <ul role="list" className="space-y-2">
            {data.talents.filter((t) => t.disclosure.commercial > 0).map((t) => (
              <li key={t.channel_id} className="rounded-2xl border border-outline-variant/70 p-2.5">
                <div className="flex items-center gap-2">
                  <a href={t.url} target="_blank" rel="noopener noreferrer" className="min-w-0 flex-1 truncate text-body-md font-medium text-on-surface hover:text-primary hover:underline">
                    {t.name}
                  </a>
                  <span className={cx('shrink-0 rounded-md px-1.5 text-label-md', TONE[t.disclosure.status])}>{t.disclosure.label}</span>
                </div>
                {t.disclosure.evidence.length > 0 && (
                  <ul className="mt-1 list-disc pl-4 text-body-sm text-on-surface-variant">{t.disclosure.evidence.map((e) => <li key={e}>{e}</li>)}</ul>
                )}
                {t.disclosure.unmarked > 0 && (
                  <button type="button" onClick={() => onAsk?.(`Pregătește un mesaj scurt pentru ${t.name} despre marcarea colaborărilor pe YouTube (ANPC): `)}
                    className="mt-1 text-label-md text-primary hover:underline">
                    Pregătește un mesaj pentru talent
                  </button>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function Changes() {
  const [changes, setChanges] = useState(null);
  const [state, run] = useAsync();
  useEffect(() => {
    fetchRadarChanges().then((r) => setChanges(r.changes)).catch(() => setChanges([]));
  }, []);
  const rescan = async () => {
    const res = await run(() => runRadarWeekly());
    if (res) setChanges((await fetchRadarChanges()).changes);
  };
  return (
    <div className="space-y-3">
      <Notice>Canalele din pipeline (fără „semnat” și „refuzat”) se recitesc săptămânal; schimbările se păstrează 30 de zile.</Notice>
      <Button variant="tonal" icon={RefreshCw} onClick={rescan} disabled={state.busy}>
        {state.busy ? 'Recitesc…' : 'Rescanează acum'}
      </Button>
      <ErrorLine error={state.error} />
      {changes && changes.length === 0 && <EmptyState icon={BellRing} title="Nimic nou">Urmărește canale din „Caută”; aici apar creșterile, agențiile noi și reclamele nemarcate.</EmptyState>}
      <ul role="list" className="space-y-1.5">
        {(changes || []).map((c, i) => (
          <li key={`${c.channel_id}-${c.kind}-${i}`} className="flex items-start gap-2 rounded-xl bg-surface-container-low px-3 py-2 text-body-sm">
            <span className="shrink-0 rounded-md bg-surface-container-high px-1.5 text-label-md text-on-surface">{c.kind}</span>
            <span className="min-w-0 flex-1 text-on-surface">
              <strong className="font-medium">{c.name || c.channel_id}</strong>: {c.label}
            </span>
            <span className="shrink-0 text-label-sm text-on-surface-variant">{date(c.at)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Pipeline({ statuses }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const load = () => fetchProspects().then(setData).catch((e) => setError(e.message));
  useEffect(() => {
    load();
  }, []);
  const move = async (p, status) => {
    await saveProspect(p.channel_id, { status });
    load();
  };
  const note = async (p, text) => {
    if (!text.trim()) return;
    await saveProspect(p.channel_id, { note: text });
    load();
  };
  const v = data?.validation;
  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <p className="min-w-0 flex-1 text-body-sm text-on-surface-variant">
          {v?.precision != null
            ? `Precizia Radarului: ${pct(v.precision, 0)} din ${v.decided} recomandări „Semnează”/„Propune” decise au mers mai departe.`
            : 'Precizia Radarului apare după primele decizii ale agenților pe recomandări.'}
        </p>
        <a href={PROSPECTS_CSV_URL} className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full border border-outline px-3 text-label-lg text-primary hover:bg-primary/8">
          <Download aria-hidden="true" className="h-4 w-4" /> CSV
        </a>
      </div>
      <ErrorLine error={error} />
      {data && data.prospects.length === 0 && <EmptyState icon={Workflow} title="Pipeline gol">Din „Caută”, „Urmărește” sau „Mută în pipeline” adaugă un canal aici.</EmptyState>}
      {data &&
        statuses.map((s) => {
          const ps = data.prospects.filter((p) => p.status === s);
          return ps.length ? (
            <section key={s} aria-label={s}>
              <h3 className="mb-1 text-label-lg text-on-surface">
                {s} <span className="text-on-surface-variant">({ps.length})</span>
              </h3>
              <ul role="list" className="space-y-1.5">
                {ps.map((p) => (
                  <ProspectRow key={p.channel_id} p={p} statuses={statuses} onMove={move} onNote={note} />
                ))}
              </ul>
            </section>
          ) : null;
        })}
    </div>
  );
}

function ProspectRow({ p, statuses, onMove, onNote }) {
  const [text, setText] = useState('');
  const rec = p.radar?.recommendation;
  return (
    <li className="rounded-xl border border-outline-variant/70 px-3 py-2">
      <div className="flex items-center gap-2">
        <a href={p.url} target="_blank" rel="noopener noreferrer" className="min-w-0 flex-1 truncate text-body-md font-medium text-on-surface hover:text-primary hover:underline">
          {p.name || p.channel_id}
        </a>
        {rec && <span className={cx('shrink-0 rounded-md px-1.5 text-label-sm', DECISION_TONE[rec.decision])} data-tooltip={`Radar: ${rec.reason}`}>{rec.decision}</span>}
        <label>
          <span className="sr-only">Status pentru {p.name || p.channel_id}</span>
          <select value={p.status} onChange={(e) => onMove(p, e.target.value)} className="h-7 rounded-full border border-outline-variant bg-transparent px-2 text-label-md text-on-surface">
            {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </label>
      </div>
      {p.notes.length > 0 && (
        <ul className="mt-1 space-y-0.5 text-body-sm text-on-surface-variant">
          {p.notes.slice(-3).map((n) => <li key={n.at}>{date(n.at)} · {n.text}</li>)}
        </ul>
      )}
      <form className="mt-1 flex gap-1" onSubmit={(e) => { e.preventDefault(); onNote(p, text); setText(''); }}>
        <label className="min-w-0 flex-1">
          <span className="sr-only">Notă pentru {p.name || p.channel_id}</span>
          <input value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} placeholder="Adaugă o notă…"
            className="h-8 w-full rounded-lg border border-outline-variant bg-transparent px-2 text-body-sm text-on-surface focus:border-primary" />
        </label>
        <Button size="sm" variant="text" type="submit" disabled={!text.trim()}>Salvează</Button>
      </form>
    </li>
  );
}
