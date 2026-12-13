import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Download, History, LayoutGrid, Link2, Scale, Search, SlidersHorizontal, Sparkles, Table2, X } from 'lucide-react';
import { Button, EmptyState, cx } from '../ui.jsx';
import { ChannelCard } from './ChannelCard.jsx';
import { ChannelTable } from './ChannelTable.jsx';
import { FIELD, FILTERS, NICHES, SORTS, TIER_LABELS, dateTime, describeSearch, downloadCsv, isChannelRef, isRecommended, sortChannels, sortLabel, usePlatform } from './format.js';
import { Chip, ErrorLine, Notice, Segmented } from './parts.jsx';

export const EMPTY_FORM = { mode: 'recruit', category: '', query: '', like: '', tier: '', brand: '', source: 'both', k: 10, prefilter: true };
export const MAX_COMPARE = 4;
const startsFor = (p) => [
  { title: 'Food, la început de drum', text: `${p.id === 'youtube' ? 'Canale' : 'Conturi'} de gătit cu 1k–20k ${p.subsLow}`, params: { category: 'food', tier: 'emergent' } },
  { title: 'Gaming & divertisment', text: `Nivel mediu, 20k–200k ${p.subsLow}`, params: { category: 'entertainment', tier: 'mid' } },
  { title: 'Beauty & modă', text: `Nivel mediu, 20k–200k ${p.subsLow}`, params: { category: 'beauty & fashion', tier: 'mid' } },
  { title: 'Viață de familie', text: 'Orice mărime', params: { category: 'family' } },
];
const EXCLUDED = { wbt: 'deja la WBT', tier: 'de altă mărime', country: 'din altă țară', language: 'în altă limbă', business: 'firme sau organizații', unreadable: 'necitibile (personale sau restricționate)' };
const STAGES = {
  find: { from: 0, to: 0.15, text: (_, site) => site.finding },
  read: { from: 0.15, to: 0.65, text: (p, site) => `Citesc ${site.theMany}: ${p.done + 1} din ${p.total}` },
  filter: { from: 0.65, to: 0.72, text: () => 'Gemini scoate emisiunile, brandurile și compilațiile' },
  check: { from: 0.72, to: 1, text: (_, site) => site.checking },
};

function Progress({ p, onCancel }) {
  const site = usePlatform();
  const s = STAGES[p?.stage] || STAGES.find;
  const value = s.from + (s.to - s.from) * (p?.total ? p.done / p.total : 0);
  const text = p ? s.text(p, site) : 'Pornesc căutarea';
  return (
    <div className="space-y-2 rounded-2xl bg-surface-container-low p-4">
      <div className="flex items-center gap-2">
        <p role="status" className="flex-1 text-body-md text-on-surface">{text}…</p>
        <Button size="sm" variant="text" onClick={onCancel}>Oprește</Button>
      </div>
      <div role="progressbar" aria-label="Căutare" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(value * 100)} className="h-1.5 overflow-hidden rounded-full bg-surface-container-highest">
        <div className="h-full rounded-full bg-primary transition-[width] duration-500 ease-standard" style={{ width: `${Math.max(3, value * 100)}%` }} />
      </div>
      <p className="text-body-sm text-on-surface-variant">{site.searchTime} Poți folosi între timp graful sau chatul.</p>
    </div>
  );
}

export function SearchView({ meta, form, setForm, search, progress, result, fromAgent, recent, onSearch, onCancel, onOpenRef, onOpen, onSave, onAsk, compared, onCompare, onClearCompare, onShowCompare, focusChannel }) {
  const p = usePlatform();
  const statuses = meta?.statuses || [];
  const set = (patch) => setForm((f) => ({ ...f, ...patch }));
  const extra = [form.like, form.brand, form.source !== 'both', form.k !== 10, !form.prefilter, form.category && !NICHES.some(([id]) => id === form.category)].filter(Boolean).length;
  const [more, setMore] = useState(false);
  const text = form.query.trim();
  const asLink = isChannelRef(text, p.id);
  const submit = (e) => {
    e.preventDefault();
    if (asLink) onOpenRef(text);
    else onSearch(form);
  };

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="space-y-3" aria-busy={search.busy || undefined}>
        <div className="flex items-center gap-1 rounded-full bg-surface-container-high py-1 pl-4 pr-1 focus-within:ring-2 focus-within:ring-primary">
          {asLink ? <Link2 aria-hidden="true" className="h-5 w-5 shrink-0 text-primary" /> : <Search aria-hidden="true" className="h-5 w-5 shrink-0 text-on-surface-variant" />}
          <label className="min-w-0 flex-1">
            <span className="sr-only">Ce cauți: cuvinte, un link de {p.one} sau un @handle</span>
            <input value={form.query} maxLength={200} onChange={(e) => set({ query: e.target.value })} placeholder="Caută o temă sau lipește un link ori @handle"
              className="h-10 w-full bg-transparent px-2 text-body-lg text-on-surface outline-none placeholder:text-on-surface-variant" />
          </label>
          {form.query && (
            <button type="button" aria-label="Șterge textul" onClick={() => set({ query: '' })} className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-on-surface-variant hover:bg-on-surface/8">
              <X aria-hidden="true" className="h-4 w-4" />
            </button>
          )}
          <Button type="submit" disabled={search.busy && !asLink}>{asLink ? `Analizează ${p.the}` : search.busy ? 'Caută…' : 'Caută'}</Button>
        </div>

        {!asLink && (
          <>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
              <Segmented label="Scop" value={form.mode} onChange={(mode) => set({ mode })}
                options={[{ id: 'recruit', label: 'Recrutare', hint: 'Creatori noi pentru roster' }, { id: 'casting', label: 'Casting', hint: 'Creatori pentru campania unui brand' }]} />
              <Segmented label={p.subs} value={form.tier} onChange={(tier) => set({ tier })} options={[{ id: '', label: 'Orice mărime' }, ...(meta?.tiers || []).map((x) => ({ id: x, label: TIER_LABELS[x] || x }))]} />
              <Button size="sm" variant="text" icon={SlidersHorizontal} aria-expanded={more} aria-controls={`radar-more-${p.id}`} onClick={() => setMore((x) => !x)} className="ml-auto">
                Mai multe opțiuni{extra ? ` (${extra})` : ''}
              </Button>
            </div>
            <div role="group" aria-label="Nișă" className="flex flex-wrap gap-1.5">
              {NICHES.map(([id, label]) => (
                <Chip key={id} selected={form.category === id} onClick={() => set({ category: form.category === id ? '' : id })}>{label}</Chip>
              ))}
            </div>
            {form.mode === 'casting' && (
              <label className="block">
                <span className="mb-1 block text-body-sm text-on-surface-variant">Brandul campaniei: scoate creatorii care au lucrat recent cu un competitor</span>
                <input value={form.brand} maxLength={80} onChange={(e) => set({ brand: e.target.value })} placeholder="ex. Coca-Cola" className={FIELD} />
              </label>
            )}
            <div id={`radar-more-${p.id}`} className={cx('grid-cols-[repeat(auto-fit,minmax(13rem,1fr))] gap-3 rounded-2xl bg-surface-container-low p-3', more ? 'grid' : 'hidden')}>
              <label className="block">
                <span className="mb-1 block text-body-sm text-on-surface-variant">Seamănă cu talentul WBT</span>
                <input value={form.like} maxLength={80} list={`radar-like-${p.id}`} onChange={(e) => set({ like: e.target.value })} placeholder="alege sau scrie un nume" className={FIELD} />
                <datalist id={`radar-like-${p.id}`}>{(meta?.like_talents || []).map((n) => <option key={n} value={n} />)}</datalist>
              </label>
              <label className="block">
                <span className="mb-1 block text-body-sm text-on-surface-variant">Sau categoria unui brand</span>
                <select value={NICHES.some(([id]) => id === form.category) ? '' : form.category} onChange={(e) => set({ category: e.target.value })} className={FIELD}>
                  <option value="">Niciuna</option>
                  {(meta?.categories || []).map((x) => <option key={x}>{x}</option>)}
                </select>
              </label>
              <label className="block">
                <span className="mb-1 block text-body-sm text-on-surface-variant">De unde</span>
                <select value={form.source} onChange={(e) => set({ source: e.target.value })} className={FIELD}>
                  <option value="both">{p.sources.both}</option>
                  <option value="search">{p.sources.search}</option>
                  <option value="graph">{p.sources.graph}</option>
                </select>
              </label>
              <label className="block">
                <span className="mb-1 block text-body-sm text-on-surface-variant">Câte rezultate</span>
                <select value={form.k} onChange={(e) => set({ k: Number(e.target.value) })} className={FIELD}>
                  {[10, 15, 20, 50, 100, 200].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              <label className="flex items-start gap-2 self-end pb-1 text-body-sm text-on-surface">
                <input type="checkbox" checked={form.prefilter} onChange={(e) => set({ prefilter: e.target.checked })} className="mt-0.5 h-4 w-4 shrink-0 accent-primary" />
                <span>Prefiltrare Gemini: doar creatori, fără emisiuni TV, branduri și compilații</span>
              </label>
            </div>
          </>
        )}
      </form>

      <ErrorLine error={search.error} />
      {search.busy && <Progress p={progress} onCancel={onCancel} />}
      {result && !search.busy && (
        <Results key={result.read_at} {...{ result, fromAgent, statuses, onOpenRef, onOpen, onSave, onAsk, compared, onCompare, focusChannel }} />
      )}
      {!result && !search.busy && (
        <>
          {recent.length > 0 && (
            <section aria-label="Căutări recente">
              <h3 className="mb-2 text-title-sm text-on-surface">Căutări recente</h3>
              <div className="flex flex-wrap gap-1.5">
                {recent.map((r) => (
                  <Chip key={r.at} onClick={() => onSearch({ ...EMPTY_FORM, ...r.params })} data-tooltip={`${r.n} rezultate · ${dateTime(r.at)}`}>
                    <History aria-hidden="true" className="h-4 w-4" /> {describeSearch(r.params)}
                  </Chip>
                ))}
              </div>
            </section>
          )}
          <section aria-label="Începe de aici">
            <h3 className="mb-2 text-title-sm text-on-surface">Începe de aici</h3>
            <ul role="list" className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,15rem),1fr))] gap-2">
              {startsFor(p).map((s) => (
                <li key={s.title}>
                  <button type="button" onClick={() => onSearch({ ...EMPTY_FORM, ...s.params })} className="flex h-full w-full items-start gap-3 rounded-2xl border border-outline-variant/70 p-4 text-left transition-colors hover:bg-on-surface/[0.04]">
                    <Sparkles aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0 text-primary" />
                    <span><span className="block text-title-sm text-on-surface">{s.title}</span><span className="block text-body-sm text-on-surface-variant">{s.text}</span></span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
          <p className="text-body-sm text-on-surface-variant">Talentele WBT nu apar în rezultate, iar cele de la alte agenții sunt marcate.</p>
        </>
      )}
      {compared.length > 0 && (
        <div className="sticky bottom-0 z-20 flex justify-center pb-1">
          <div role="group" aria-label="Comparație" className="flex items-center gap-2 rounded-full bg-inverse-surface py-1.5 pl-4 pr-1.5 text-inverse-on-surface shadow-elevation-3">
            <span role="status" className="text-label-lg">{compared.length === 1 ? `Un ${p.one} ales, mai alege unul` : `${compared.length} ${p.many} alese`}</span>
            <button type="button" onClick={onClearCompare} className="h-8 rounded-full px-3 text-label-lg hover:bg-inverse-on-surface/10">Golește</button>
            <button type="button" onClick={onShowCompare} disabled={compared.length < 2} className="inline-flex h-8 items-center gap-1.5 rounded-full bg-inverse-primary px-3 text-label-lg text-inverse-surface disabled:opacity-40">
              <Scale aria-hidden="true" className="h-4 w-4" /> Compară
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

/** What the prefilter took out, with the reason: the model can be wrong, so each one can still be opened. */
function Removed({ prefilter, onOpenRef }) {
  const p = usePlatform();
  if (!prefilter || prefilter.status === 'off') return null;
  const { removed = [], status, unchecked } = prefilter;
  return (
    <>
      {status === 'unavailable' && <Notice>Prefiltrarea Gemini nu a răspuns: lista poate conține și emisiuni sau branduri.</Notice>}
      {status === 'partial' && <Notice>Prefiltrarea Gemini nu a verificat {unchecked} {p.many}: lista poate conține și emisiuni sau branduri.</Notice>}
      {removed.length > 0 && (
        <details className="rounded-2xl bg-surface-container-low px-4 py-2">
          <summary className="cursor-pointer text-label-lg text-on-surface">Scoase de prefiltrarea Gemini: {removed.length}</summary>
          <ul role="list" className="scroll-thin mt-2 max-h-72 divide-y divide-outline-variant/60 overflow-y-auto">
            {removed.map((x) => (
              <li key={x.channel_id} className="py-1.5 text-body-sm text-on-surface-variant">
                <button type="button" onClick={() => onOpenRef(x.channel_id)} className="text-label-lg text-on-surface hover:text-primary hover:underline">{x.name}</button>
                {' '}· {x.why}{x.reason && ` · ${x.reason}`}
              </li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

function Results({ result, fromAgent, statuses, onOpenRef, onOpen, onSave, onAsk, compared, onCompare, focusChannel }) {
  const p = usePlatform();
  const [sort, setSort] = useState({ key: 'score', dir: 'desc' });
  const [on, setOn] = useState([]);
  const [layout, setLayout] = useState('cards');
  const all = result.candidates;
  // Only the filters that would narrow this list, with how many channels each keeps.
  const filters = FILTERS.map(([id, label, test]) => ({ id, label: { long: p.formats[0], shorts: p.formats[1] }[id] || label, test, n: all.filter(test).length })).filter((f) => f.n > 0 && f.n < all.length);
  const list = useMemo(() => sortChannels(all.filter((c) => filters.every((f) => !on.includes(f.id) || f.test(c))), sort), [all, on, sort]);
  const full = compared.length >= MAX_COMPARE;
  const excluded = Object.entries(result.excluded || {}).filter(([k, n]) => n && EXCLUDED[k]).map(([k, n]) => `${n} ${EXCLUDED[k]}`);
  // The agent or the graph points to a channel: it must be visible, whatever was filtered.
  const focused = useRef(null);
  useEffect(() => {
    if (focusChannel && focusChannel !== focused.current) {
      focused.current = focusChannel;
      setOn([]);
      setLayout('cards');
    }
  }, [focusChannel]);

  if (!all.length) {
    return (
      <>
        {result.partial && <Notice>Listă parțială. {result.partial_reason}</Notice>}
        <EmptyState icon={Search} title={`Niciun ${p.one} potrivit`}>Încearcă altă mărime, altă nișă sau alte cuvinte.{excluded.length > 0 && ` Am scos ${excluded.join(', ')}.`}</EmptyState>
        <Removed prefilter={result.prefilter} onOpenRef={onOpenRef} />
      </>
    );
  }
  return (
    <section aria-label="Rezultate" className="space-y-3">
      <div>
        <h3 className="text-title-md text-on-surface">
          {all.filter(isRecommended).length} de {result.mode === 'casting' ? 'propus' : 'contactat'} din {all.length} {p.many}{fromAgent ? ', găsite de agent' : ''}
        </h3>
        <p className="text-body-sm text-on-surface-variant">
          {[describeSearch({ query: result.query, category: result.category, like: result.like?.name, tier: result.tier, brand: result.brand?.name }),
            result.n_read != null && `alese din ${result.n_read} citite`, excluded.length > 0 && `scoase: ${excluded.join(', ')}`].filter(Boolean).join(' · ')}
        </p>
      </div>
      {result.partial && <Notice>Listă parțială. {result.partial_reason}</Notice>}
      <Removed prefilter={result.prefilter} onOpenRef={onOpenRef} />
      <div className="flex flex-wrap items-center gap-1.5">
        {filters.map((f) => (
          <Chip key={f.id} selected={on.includes(f.id)} onClick={() => setOn((x) => (x.includes(f.id) ? x.filter((y) => y !== f.id) : [...x, f.id]))}>
            {f.label} <span className="opacity-70">{f.n}</span>
          </Chip>
        ))}
        <div className="ml-auto flex items-center gap-2">
          <label>
            <span className="sr-only">Sortează după</span>
            <select value={sort.key} onChange={(e) => setSort({ key: e.target.value, dir: 'desc' })} className="h-9 rounded-full border border-outline bg-transparent px-3 text-label-lg text-on-surface">
              {Object.keys(SORTS).map((k) => <option key={k} value={k}>Sortează: {sortLabel(k, p)}</option>)}
            </select>
          </label>
          <Segmented label="Afișare" value={layout} onChange={setLayout} options={[{ id: 'cards', label: 'Carduri', icon: LayoutGrid }, { id: 'table', label: 'Tabel', icon: Table2 }]} />
          <Button size="sm" variant="text" icon={Download} onClick={() => downloadCsv(list, p)}>CSV</Button>
        </div>
      </div>
      <p role="status" className="sr-only">{list.length} {p.many} afișate, sortate după {sortLabel(sort.key, p)}</p>
      {list.length === 0 && <EmptyState icon={SlidersHorizontal} title={`Niciun ${p.one} nu trece toate filtrele`}>Scoate unul dintre filtrele de mai sus.</EmptyState>}
      {list.length > 0 && layout === 'table' && (
        <ChannelTable list={list} sort={sort} onSort={setSort} statuses={statuses} onOpen={onOpen} onSave={onSave} compared={compared} onCompare={onCompare} compareFull={full} />
      )}
      {layout === 'cards' && (
        <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,22rem),1fr))] gap-3">
          {list.map((c) => (
            <ChannelCard key={c.channel_id} c={c} benchmark={result.benchmarks?.[c.tier]} statuses={statuses} onOpen={onOpen} onSave={onSave} onAsk={onAsk}
              compared={compared.includes(c.channel_id)} onCompare={onCompare} compareFull={full} highlighted={focusChannel === c.channel_id} />
          ))}
        </div>
      )}
      <p className="text-label-sm text-on-surface-variant">{result.disclaimer}</p>
    </section>
  );
}
