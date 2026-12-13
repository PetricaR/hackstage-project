import React, { useEffect, useState } from 'react';
import { ArrowLeft, ChevronDown, Copy, ExternalLink, Mail, MessageSquarePlus, ScanSearch, Share2 } from 'lucide-react';
import { checkAllConflicts, checkCreatorConflict, fetchRadarChannel } from '../../lib/api.js';
import { Button, Spinner, cx } from '../ui.jsx';
import { CHECKS, FIELD, brandTies, cadence, capital, compact, dateTime, day, daysAgo, duration, interactionsOf, nicheLabel, num, onInteractions, pct, postUrl, score100, usePlatform, versusTier } from './format.js';
import { Avatar, CheckIcon, Decision, ErrorLine, PipelineSelect, Segmented, Stat, Trend, rangeNote } from './parts.jsx';
import { ContentAnalysis } from './ContentAnalysis.jsx';
import { UploadsChart } from './UploadsChart.jsx';

const medianOf = (xs) => {
  const s = xs.filter((x) => x != null).sort((a, b) => a - b);
  return s.length ? (s[Math.floor((s.length - 1) / 2)] + s[Math.ceil((s.length - 1) / 2)]) / 2 : null;
};

function Section({ title, aside, children }) {
  return (
    <section aria-label={title} className="rounded-2xl border border-outline-variant/70 p-4">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <h3 className="flex-1 text-title-sm text-on-surface">{title}</h3>
        {aside}
      </div>
      {children}
    </section>
  );
}

/**
 * One channel in depth. `target` is { ref, card?, benchmark?, mode, category, brand }: the card of a search keeps its score and
 * verdict (they were computed against that search); a pasted link or a pipeline row gets its own.
 * `brands` are the graph's brands, for the conflict check; `onShowOnGraph(c)` points at a saved channel on the graph.
 */
export function ChannelDetail({ target, pipeline, statuses, onBack, backLabel, onSave, onNote, onAsk, onLoaded, onNotify, brands, onShowOnGraph }) {
  const p = usePlatform();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const ctrl = new AbortController();
    setData(null);
    setError('');
    fetchRadarChannel(target.ref, { mode: target.mode, category: target.category, brand: target.brand, platform: p.id, signal: ctrl.signal })
      .then((r) => {
        if (ctrl.signal.aborted) return;
        setData(r);
        onLoaded?.(r);
      })
      .catch((e) => !ctrl.signal.aborted && setError(e.message));
    return () => ctrl.abort();
  }, [target.ref, attempt]);

  const base = data ? { ...data.candidate, ...target.card } : target.card;
  const c = base && { ...base, pipeline: pipeline || base.pipeline };
  const d = data?.detail;
  return (
    <div className="space-y-4">
      <Button variant="text" size="sm" icon={ArrowLeft} onClick={onBack}>{backLabel}</Button>
      <ErrorLine error={error} />
      {error && <Button variant="tonal" size="sm" onClick={() => setAttempt((n) => n + 1)}>Încearcă din nou</Button>}
      {!c && !error && (
        <p role="status" className="flex items-center gap-2 text-body-md text-on-surface-variant">
          <Spinner className="h-4 w-4 text-primary" /> Citesc {p.the} și îl verific…
        </p>
      )}
      {c && <Body c={c} d={d} loading={!data && !error} benchmark={target.benchmark} prospect={data?.prospect} statuses={statuses} onSave={onSave} onNote={onNote} onAsk={onAsk} onNotify={onNotify} disclaimer={data?.disclaimer}
        brands={brands} brand={target.brand} onShowOnGraph={onShowOnGraph} />}
    </div>
  );
}

function Body({ c, d, loading, benchmark, prospect, statuses, onSave, onNote, onAsk, onNotify, disclaimer, brands, brand, onShowOnGraph }) {
  const p = usePlatform();
  const { growth: g = {}, performance: perf = {}, stats: st = {}, checks = {}, contacts = {} } = c;
  const [allCollabs, setAllCollabs] = useState(false);
  const feed = onInteractions(c);
  const tier = feed ? null : benchmark; // the benchmarks are over views
  const contactRows = [
    contacts.email && ['Email', contacts.email, `mailto:${contacts.email}`],
    contacts.instagram && p.id !== 'instagram' && ['Instagram', `@${contacts.instagram}`, `https://www.instagram.com/${contacts.instagram}`],
    contacts.tiktok && ['TikTok', `@${contacts.tiktok}`, `https://www.tiktok.com/@${contacts.tiktok}`],
    contacts.website && ['Site', contacts.website.replace(/^https?:\/\//, ''), contacts.website],
  ].filter(Boolean);
  const copy = (text) => navigator.clipboard.writeText(text).then(() => onNotify?.(`Copiat: ${text}`), () => onNotify?.('Nu am putut copia.'));
  return (
    <>
      <header className="flex flex-wrap items-center gap-4">
        <Avatar src={c.avatar} className="h-16 w-16" />
        <div className="min-w-0 flex-1 basis-60">
          <h2 className="text-title-lg text-on-surface">{c.name}</h2>
          <p className="text-body-sm text-on-surface-variant">
            {[c.handle, (c.families || []).slice(0, 2).map(nicheLabel).join(', '), st.created_at && `pe ${p.name} din ${new Date(st.created_at).getFullYear()}`].filter(Boolean).join(' · ')}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <PipelineSelect c={c} statuses={statuses} onSave={onSave} />
          <Button size="sm" variant="tonal" icon={Mail} onClick={() => onAsk(c, 'contact')}>Scrie primul mesaj</Button>
          <Button size="sm" variant="text" icon={MessageSquarePlus} onClick={() => onAsk(c)}>Întreabă agentul</Button>
          {onShowOnGraph && (
            <Button size="sm" variant="text" icon={Share2} aria-disabled={c.pipeline ? undefined : 'true'} className="aria-disabled:cursor-default aria-disabled:text-on-surface/38 aria-disabled:hover:bg-transparent" onClick={() => c.pipeline && onShowOnGraph(c)}
              data-tooltip={c.pipeline ? 'Lângă brandurile din graf văzute în postările lui; nu intră în graf' : `Apare pe graf după ce adaugi ${p.the} în pipeline`}>
              Arată pe graf
            </Button>
          )}
          <a href={c.url} target="_blank" rel="noopener noreferrer" className="inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-label-md text-primary hover:bg-primary/8">
            <ExternalLink aria-hidden="true" className="h-4 w-4" /> {p.name}
          </a>
        </div>
      </header>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-2xl bg-surface-container-low p-4">
        <Decision rec={c.recommendation} />
        <p className="min-w-0 flex-1 basis-60 text-body-md text-on-surface">{c.recommendation?.reason}</p>
        <p className="text-title-md text-on-surface">{score100(c.score)}<span className="text-body-sm text-on-surface-variant">/100 · încredere {c.confidence}</span></p>
      </div>

      <dl className="grid grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))] gap-x-4 gap-y-4 px-1">
        <Stat label={p.subs} value={c.subs == null ? 'ascunși' : num(c.subs)}
          note={st.subs_change ? `${st.subs_change.diff >= 0 ? '+' : ''}${num(st.subs_change.diff)} în ${st.subs_change.days} zile` : 'evoluție: de la a doua citire'} />
        <Stat label={feed ? 'Interacțiuni tipice' : 'Vizualizări tipice'} value={num(feed ? perf.interactions_median : perf.views_median)} note={rangeNote(st)} tooltip={`Mediana; dedesubt, intervalul în care intră jumătate dintre ultimele 20 de ${p.uploads}`} />
        <Stat label="Trend" value={<Trend ratio={g.ratio} />} note={g.consistent != null ? `${Math.round(g.consistent * (g.n_recent || 10))} din ${g.n_recent || 10} mai sus ca înainte` : `prea puține ${p.uploads}`} />
        <Stat label="Engagement" value={pct(perf.engagement, 2)} note={tier ? `${versusTier(perf.engagement, tier.engagement) || ''} (${pct(tier.engagement)})` : feed ? `din ${p.subsLow}` : 'like-uri + comentarii'} />
        {!feed && <Stat label={`Vizualizări / ${p.subsLow}`} value={pct(perf.views_per_sub, 0)} note={tier ? `${versusTier(perf.views_per_sub, tier.views_per_sub) || ''} (${pct(tier.views_per_sub, 0)})` : null} />}
        <Stat label={`${capital(p.uploads)} / lună`} value={cadence(c)} note={`ultima ${daysAgo(g.last_upload_days)}`} />
        {p.id === 'youtube' && <Stat label="Total vizualizări" value={compact(st.total_views)} note={st.video_count != null ? `${num(st.video_count)} videoclipuri` : null} />}
        <Stat label={feed ? 'Interacțiuni în 30 de zile' : p.id === 'youtube' ? 'Pe clipurile din 30 de zile' : 'Pe Reels din 30 de zile'} value={`${compact(st.views_on_uploads_30d)}${st.uploads_30d_capped ? '+' : ''}`} note={`${num(st.uploads_30d)}${st.uploads_30d_capped ? '+' : ''} ${p.uploads}`}
          tooltip={`Suma ${feed ? 'interacțiunilor adunate' : 'vizualizărilor adunate'} până acum de ${p.items} publicate în ultimele 30 de zile`} />
      </dl>

      {loading && (
        <p role="status" className="flex items-center gap-2 text-body-sm text-on-surface-variant"><Spinner className="h-4 w-4 text-primary" /> Încarc {p.items}…</p>
      )}
      {d && p.content && <ContentAnalysis channelId={c.channel_id} uploads={d.uploads} onNotify={onNotify} />}
      {d && <Uploads uploads={d.uploads} feed={feed} />}

      {d && (
        <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,19rem),1fr))] gap-4">
          <Section title="Formate">
            <table className="w-full text-body-sm text-on-surface">
              <thead className="text-label-sm text-on-surface-variant">
                <tr><th className="py-1 text-left font-medium">Format</th><th className="text-right font-medium">Nr.</th><th className="text-right font-medium">Viz. mediane</th><th className="text-right font-medium">Engagement</th>{p.durations && <th className="text-right font-medium">Durată</th>}</tr>
              </thead>
              <tbody className="tabular-nums">
                {d.formats.map((f) => (
                  <tr key={f.label} className="[&>*]:border-t [&>*]:border-outline-variant/60">
                    <th scope="row" className="py-1.5 text-left font-normal">
                      <span aria-hidden="true" className={cx('mr-1.5 inline-block h-2.5 w-2.5 rounded-sm', f.short ? 'bg-viz-2' : 'bg-viz-1')} />{f.label}
                    </th>
                    <td className="text-right">{f.n}</td><td className="text-right">{compact(f.views_median)}</td><td className="text-right">{pct(f.engagement)}</td>{p.durations && <td className="text-right">{duration(f.duration_median_s)}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </Section>
          <Section title="Când postează">
            <Weekdays days={d.weekdays} />
            {st.gap_days != null && <p className="mt-2 text-body-sm text-on-surface-variant">De obicei, {st.gap_days < 0.75 ? 'de mai multe ori pe zi' : st.gap_days < 1.5 ? 'cam o dată pe zi' : `la ${Math.round(st.gap_days)} zile`}. Ora României.</p>}
          </Section>
        </div>
      )}

      {d && (
        <Section title={`Colaborări (${d.collabs.length})`}>
          {d.collabs.length === 0 ? (
            <p className="text-body-sm text-on-surface-variant">Nicio colaborare vizibilă în ultimele {c.videos_read} {p.uploads}.</p>
          ) : (
            <ul role="list" className="divide-y divide-outline-variant/60">
              {[...d.collabs].sort((a, b) => a.marked - b.marked).slice(0, allCollabs ? undefined : 5).map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2 text-body-sm">
                  <div className="min-w-0 flex-1 basis-56">
                    <a href={postUrl(x)} target="_blank" rel="noopener noreferrer" className="line-clamp-1 text-body-md text-on-surface hover:text-primary hover:underline">{x.title}</a>
                    <p className="text-on-surface-variant">
                      {[x.brands.join(', ') || 'brand neidentificat', x.promo_code && `cod ${x.promo_code}`, x.affiliate && 'link afiliat', day(x.published), (x.views != null || p.id === 'youtube') && `${compact(x.views)} vizualizări`].filter(Boolean).join(' · ')}
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1 text-on-surface"><CheckIcon status={x.marked ? 'green' : 'yellow'} />{x.marked ? 'Marcată' : 'Posibil nemarcată'}</span>
                </li>
              ))}
            </ul>
          )}
          {d.collabs.length > 5 && <Button variant="text" size="sm" onClick={() => setAllCollabs((x) => !x)}>{allCollabs ? 'Arată mai puține' : `Arată toate cele ${d.collabs.length}`}</Button>}
        </Section>
      )}

      {brands?.length > 0 && c.checks?.disclosure && <BrandConflict c={c} collabs={d?.collabs} brands={brands} initial={brand} />}

      <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,19rem),1fr))] gap-4">
        <Section title="Verificări">
          <ul role="list" className="space-y-2 text-body-sm text-on-surface">
            {CHECKS.concat([['agency', 'Agenție']]).map(([k, label]) => {
              const ch = checks[k] || { status: 'unknown', label: 'Neverificat' };
              const status = { competitor: 'yellow', possible: 'yellow', wbt: 'green', none: 'unknown' }[ch.status] || ch.status;
              return (
                <li key={k} className="flex items-start gap-2">
                  <CheckIcon status={status} />
                  <div className="min-w-0">
                    <p><span className="font-medium">{label}:</span> {ch.label}</p>
                    {/* Collaborations are listed above, video by video. */}
                    {k !== 'disclosure' && ch.evidence?.length > 0 && <ul className="list-disc pl-4 text-on-surface-variant">{ch.evidence.map((e) => <li key={e} className="break-words">{e}</li>)}</ul>}
                  </div>
                </li>
              );
            })}
          </ul>
        </Section>
        <Section title="Din ce e făcut scorul">
          <ul role="list" className="space-y-2 text-body-sm text-on-surface">
            {(c.score_parts || []).map((p) => (
              <li key={p.key}>
                <div className="flex justify-between gap-2"><span>{p.label}</span><span className="tabular-nums text-on-surface-variant">{p.value == null ? 'nu intră în scor' : `${score100(p.value)} · pondere ${Math.round(p.weight * 100)}%`}</span></div>
                <div aria-hidden="true" className="mt-1 h-1.5 overflow-hidden rounded-full bg-surface-container-high"><div className="h-full rounded-full bg-primary" style={{ width: `${score100(p.value || 0)}%` }} /></div>
              </li>
            ))}
          </ul>
          {c.missing?.length > 0 && <p className="mt-2 text-body-sm text-on-surface-variant">Lipsește: {c.missing.join('; ')}.</p>}
        </Section>
        <Section title="Contact">
          {contactRows.length === 0 && <p className="text-body-sm text-on-surface-variant">{p.noContact}</p>}
          <ul role="list" className="space-y-1 text-body-md">
            {contactRows.map(([label, text, href]) => (
              <li key={label} className="flex items-center gap-2">
                <span className="w-20 shrink-0 text-body-sm text-on-surface-variant">{label}</span>
                <a href={href} target="_blank" rel="noopener noreferrer" className="min-w-0 flex-1 truncate text-primary hover:underline">{text}</a>
                <button type="button" aria-label={`Copiază ${label}`} onClick={() => copy(text)} className="inline-flex h-8 w-8 items-center justify-center rounded-full text-on-surface-variant hover:bg-on-surface/8"><Copy aria-hidden="true" className="h-4 w-4" /></button>
              </li>
            ))}
          </ul>
          <div className="mt-3 space-y-1 text-body-sm text-on-surface-variant">
            {c.roster?.label && <p>Rosterul WBT: {c.roster.label}{c.roster.competes_with?.length ? `; seamănă cu ${c.roster.competes_with.map((x) => x.name).join(', ')}` : ''}.</p>}
            {c.graph_match && <p>În graf: {c.graph_match.name} (după {c.graph_match.how}).</p>}
            {c.sources?.length > 0 && <p>Găsit prin: {c.sources.join(' · ')}</p>}
          </div>
        </Section>
        <Notes c={c} prospect={prospect} onNote={onNote} />
      </div>
      {d?.description && (
        <details className="group/d text-body-sm text-on-surface-variant">
          <summary className="inline-flex cursor-pointer list-none items-center gap-1 text-label-lg text-primary [&::-webkit-details-marker]:hidden">
            <ChevronDown aria-hidden="true" className="h-4 w-4 transition-transform group-open/d:rotate-180" /> {p.about}
          </summary>
          <p className="mt-2 whitespace-pre-line break-words">{d.description}</p>
        </details>
      )}
      <p className="text-label-sm text-on-surface-variant">Citit de pe {p.name} la {dateTime(c.read_at)}. {disclaimer}</p>
    </>
  );
}

const years = ([a, b]) => (a === b ? `${a}` : `${a}–${b}`);
const VERDICT = {
  conflict: ['red', (r) => `Conflict cu ${r.brand}`],
  unverified: ['unknown', () => 'Neverificat: a lucrat cu un competitor, dar graful nu știe când'],
  warning: ['yellow', () => 'Doar colaborări mai vechi cu competitori: de discutat cu brandul'],
  ok: ['green', (r) => `Niciun competitor al ${r.brand} printre brandurile văzute`],
};

const ALL = 'all'; // the automatic check: every graph brand at once
const plural = (n, one, many) => `${n} ${n === 1 ? one : n % 100 === 0 || n % 100 > 19 ? `de ${many}` : many}`;
const brandsN = (n) => plural(n, 'brand', 'branduri');

/** The automatic check: which graph brands this creator clashes with, under the collaboration that causes it. A brand opens its own check. */
function AllConflicts({ r, onPick }) {
  const p = usePlatform();
  const [tone, text] = {
    conflict: ['red', `Conflict cu ${brandsN(r.n_conflict)} din ${r.brands_checked} verificate`],
    unverified: ['unknown', `Neverificat pentru ${brandsN(r.n_unverified)}: a lucrat cu competitori, dar graful nu știe când`],
    warning: ['yellow', `Niciun conflict recent; colaborări mai vechi cu competitori ai ${r.n_warning === 1 ? 'unui brand' : brandsN(r.n_warning)}`],
    ok: ['green', `Niciun conflict cu cele ${brandsN(r.brands_checked)} verificate`],
    unknown: ['unknown', 'Nu am cu ce compara: nicio colaborare cu un brand din graf. Nu înseamnă că nu există conflicte'],
  }[r.verdict];
  const groups = (title, rows) => rows.length > 0 && (
    <div>
      <h4 className="text-label-lg text-on-surface-variant">{title}</h4>
      <ul role="list" className="mt-1 space-y-3">
        {rows.map((x) => (
          <li key={x.brand_id}>
            <p>
              A lucrat cu <span className="font-medium">{x.brand}</span>
              <span className="text-on-surface-variant"> · {[x.subcategory, x.last_year, x.sources.map((s) => (s === 'posts' ? 'din postări' : 'din graf')).join(' și ')].filter(Boolean).join(' · ')}</span>
            </p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {x.blocks.map((b) => (
                <button key={b.id} type="button" onClick={() => onPick(b.id)} aria-label={`Vezi verificarea pentru ${b.name}`}
                  className="rounded-full border border-outline-variant px-2.5 py-0.5 text-label-md text-on-surface hover:bg-on-surface/8">{b.name}</button>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
  return (
    <div className="space-y-3 text-body-sm text-on-surface">
      <p className="flex items-start gap-2 text-body-md"><CheckIcon status={tone} />{text}</p>
      {groups('În conflict cu', r.conflicts)}
      {groups('Neverificat: colaborări fără dată', r.undated || [])}
      {groups('De discutat: colaborări mai vechi', r.older)}
      {r.brands_seen.length > 0 && <p className="text-on-surface-variant">Branduri din graf cu care a lucrat: {r.brands_seen.join(', ')}.</p>}
      <p className="text-label-sm text-on-surface-variant">
        Regula: {r.rule}. O colaborare cu un brand pe care graful nu-l are, una nedeclarată sau una din afara celor mai recente {p.uploads} nu apare aici.
      </p>
    </div>
  );
}

/**
 * Would this creator clash with a brand: the competitors (same subcategory, another group) among the graph brands seen in the
 * posts read, and the graph's own ties when it knows the creator. Calls neither YouTube nor Instagram: the brands are on the page already,
 * so it runs by itself when the channel opens: for the campaign's brand when the search had one, else for every graph brand.
 */
function BrandConflict({ c, collabs, brands, initial }) {
  const p = usePlatform();
  const start = brands.find((b) => b.id === initial || b.name === initial)?.id || ALL;
  const [brand, setBrand] = useState(start);
  const [run, setRun] = useState(0); // the button again: retries after an error
  const [state, setState] = useState({ busy: false, error: '', result: null });
  const ties = brandTies(c);
  const talentId = c.graph_match?.talent_id;
  useEffect(() => {
    if (!brand) return setState({ busy: false, error: '', result: null });
    const ctrl = new AbortController();
    setState((s) => ({ ...s, busy: true, error: '' }));
    (brand === ALL ? checkAllConflicts({ brandTies: ties, talentId, signal: ctrl.signal }) : checkCreatorConflict({ brand, brandTies: ties, talentId, signal: ctrl.signal }))
      .then((result) => !ctrl.signal.aborted && setState({ busy: false, error: '', result }))
      .catch((e) => !ctrl.signal.aborted && setState({ busy: false, error: e.message, result: null }));
    return () => ctrl.abort();
  }, [brand, run, talentId, c.channel_id, c.read_at]);

  const groups = Object.entries(brands.reduce((acc, b) => ((acc[b.subcategory] ||= []).push(b), acc), {})).sort(([a], [b]) => a.localeCompare(b));
  // By the shape of the result, not by `brand`: it changes one render before the new result is asked for.
  const all = state.result?.brands_checked != null ? state.result : null;
  const r = all ? null : state.result;
  const posts = r?.from_posts;
  const graph = r?.from_graph;
  const undated = graph?.undated || [];
  const noCompetitors = r && r.n_competitors === 0;
  const [tone, say] = noCompetitors ? ['unknown', () => `Graful nu știe competitori ai ${r.brand} (${r.subcategory}): verificarea nu are cu ce compara`] : VERDICT[r?.verdict] || [];
  const videosOf = (name) => (collabs || []).filter((x) => x.brands.includes(name)).slice(0, 3);
  const Row = ({ x, older }) => (
    <li>
      <p>
        <span className="font-medium">{x.brand}</span> · {years(x.years)} · {x.videos === 1 ? `1 ${p.upload}` : `${x.videos} ${p.uploads}`}
        {older && <span className="text-on-surface-variant"> · mai vechi de fereastra regulii</span>}
      </p>
      {videosOf(x.brand).length > 0 && (
        <ul className="list-disc pl-4 text-on-surface-variant">
          {videosOf(x.brand).map((v) => <li key={v.id}><a href={postUrl(v)} target="_blank" rel="noopener noreferrer" className="hover:text-primary hover:underline">{v.title}</a> · {day(v.published)}</li>)}
        </ul>
      )}
    </li>
  );
  return (
    <Section title="Conflict cu un brand"
      aside={<>
        <Button size="sm" variant="tonal" icon={ScanSearch} disabled={state.busy} onClick={() => { setBrand(ALL); setRun((n) => n + 1); }}>Verifică automat</Button>
        <label className="flex min-w-0 items-center gap-2 text-body-sm text-on-surface-variant">
          <span className="shrink-0">Pentru</span>
          <select value={brand} onChange={(e) => setBrand(e.target.value)} className={cx(FIELD, 'min-w-0 max-w-[16rem]')}>
            <option value="">alege un brand din graf…</option>
            <option value={ALL}>toate brandurile din graf</option>
            {groups.map(([sub, bs]) => (
              <optgroup key={sub} label={sub}>{bs.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</optgroup>
            ))}
          </select>
        </label>
      </>}>
      {!brand && (
        <p className="text-body-sm text-on-surface-variant">
          Verifică automat toate brandurile din graf sau alege brandul campaniei: caut colaborări recente cu un competitor (aceeași subcategorie, alt grup).
          {' '}{ties.length ? `Din postările citite, ${ties.length === 1 ? 'un brand e' : `${new Set(ties.map((t) => t.brand_id)).size} branduri sunt`} în graf.` : 'În postările citite nu e niciun brand din graf.'}
          {talentId && ` Graful îl are deja ca talent (${c.graph_match.name}): adaug și legăturile de acolo.`}
        </p>
      )}
      {state.busy && <p role="status" className="flex items-center gap-2 text-body-sm text-on-surface-variant"><Spinner className="h-4 w-4 text-primary" /> Verific…</p>}
      <ErrorLine error={state.error} />
      {all && !state.busy && <AllConflicts r={all} onPick={setBrand} />}
      {r && !state.busy && (
        <div className="space-y-3 text-body-sm text-on-surface">
          <p className="flex items-start gap-2 text-body-md"><CheckIcon status={tone} />{say(r)}</p>
          {(posts.conflicts.length > 0 || posts.older.length > 0) && (
            <div>
              <h4 className="text-label-lg text-on-surface-variant">Din postările citite</h4>
              <ul role="list" className="mt-1 space-y-2">
                {posts.conflicts.map((x) => <Row key={x.brand_id} x={x} />)}
                {posts.older.map((x) => <Row key={x.brand_id} x={x} older />)}
              </ul>
            </div>
          )}
          {graph && (graph.conflicts.length > 0 || undated.length > 0 || graph.older_or_same_group.some((x) => !x.same_group)) && (
            <div>
              <h4 className="text-label-lg text-on-surface-variant">Din graf ({graph.talent})</h4>
              <ul role="list" className="mt-1 space-y-2">
                {[...graph.conflicts, ...undated, ...graph.older_or_same_group.filter((x) => !x.same_group)].map((x) => (
                  <li key={`${x.brand_id}${x.years}`}>
                    <p><span className="font-medium">{x.brand}</span> · {undated.includes(x) ? 'an necunoscut, de verificat' : years(x.years.map((y) => y ?? '?'))}{!graph.conflicts.includes(x) && !undated.includes(x) && <span className="text-on-surface-variant"> · mai vechi de fereastra regulii</span>}</p>
                    {x.evidence?.filter((e) => e.source_url).slice(0, 2).map((e) => (
                      <a key={e.source_url} href={e.source_url} target="_blank" rel="noopener noreferrer" className="block truncate text-on-surface-variant hover:text-primary hover:underline">{e.source_url.replace(/^https?:\/\//, '')}</a>
                    ))}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {(posts.same_group.length > 0 || graph?.older_or_same_group.some((x) => x.same_group)) && (
            <p className="text-on-surface-variant">
              Același grup cu {r.brand} (nu e conflict): {[...new Set([...posts.same_group, ...(graph?.older_or_same_group || []).filter((x) => x.same_group)].map((x) => x.brand))].join(', ')}.
            </p>
          )}
          <p className="text-label-sm text-on-surface-variant">
            Regula: {r.rule}. Se văd doar brandurile din graf numite în ultimele {c.videos_read} {p.uploads}; o colaborare cu un brand pe care graful nu-l are, sau una nedeclarată, nu apare aici.
          </p>
        </div>
      )}
    </Section>
  );
}

function Uploads({ uploads, feed }) {
  const p = usePlatform();
  const both = new Set(uploads.map((u) => u.short)).size > 1;
  const [fmt, setFmt] = useState('all');
  const [order, setOrder] = useState('recent');
  const [all, setAll] = useState(false);
  const shown = uploads.filter((u) => fmt === 'all' || u.short === (fmt === 'shorts'));
  // Instagram gives no views on feed posts: there, likes + comments.
  const metric = p.id === 'instagram' && (fmt === 'long' || (fmt === 'all' && feed)) ? 'interactions' : 'views';
  const value = metric === 'views' ? (u) => u.views : interactionsOf;
  const list = [...shown].sort((a, b) => (order === 'top' ? (value(b) || 0) - (value(a) || 0) : (b.published || '').localeCompare(a.published || '')));
  return (
    <Section title={`Ultimele ${uploads.length} ${p.uploads}`}
      aside={both && <Segmented label="Format" value={fmt} onChange={setFmt} options={[{ id: 'all', label: 'Toate' }, { id: 'long', label: p.formats[0] }, { id: 'shorts', label: p.formats[1] }]} />}>
      <UploadsChart uploads={shown} metric={metric} median={medianOf(shown.map(value))} />
      <div className="mt-4 flex gap-4 border-b border-outline-variant/60">
        {[['recent', 'Cele mai noi'], ['top', metric === 'views' ? 'Cele mai văzute' : 'Cele mai apreciate']].map(([id, label]) => (
          <button key={id} type="button" aria-pressed={order === id} onClick={() => setOrder(id)}
            className={cx('-mb-px border-b-2 pb-2 text-label-lg', order === id ? 'border-primary text-primary' : 'border-transparent text-on-surface-variant hover:text-on-surface')}>{label}</button>
        ))}
      </div>
      <ul role="list" className="divide-y divide-outline-variant/60">
        {list.slice(0, all ? undefined : 5).map((u) => (
          <li key={u.id} className="flex items-center gap-3 py-2">
            {p.id === 'youtube' && <a href={postUrl(u)} target="_blank" rel="noopener noreferrer" tabIndex={-1} aria-hidden="true" className="relative h-12 w-[5.25rem] shrink-0 overflow-hidden rounded-lg bg-surface-container-high">
              <img src={`https://i.ytimg.com/vi/${u.id}/default.jpg`} alt="" loading="lazy" referrerPolicy="no-referrer" className="h-full w-full object-cover" />
              <span className="absolute bottom-0.5 right-0.5 rounded bg-black/75 px-1 text-[10px] leading-4 text-white">{duration(u.duration_s)}</span>
            </a>}
            <div className="min-w-0 flex-1">
              <a href={postUrl(u)} target="_blank" rel="noopener noreferrer" className="block truncate text-body-md text-on-surface hover:text-primary hover:underline">{u.title}</a>
              <p className="text-body-sm text-on-surface-variant">{[day(u.published), p.formats[u.short ? 1 : 0], u.collab && 'colaborare'].filter(Boolean).join(' · ')}</p>
            </div>
            <div className="shrink-0 text-right tabular-nums">
              <p className="text-label-lg text-on-surface">{p.id === 'instagram' && u.views == null ? `${compact(interactionsOf(u))} int.` : compact(u.views)}</p>
              <p className="text-label-sm text-on-surface-variant">{u.likes == null ? 'like-uri ascunse' : `${compact(u.likes)} like · ${compact(u.comments)} com.`}</p>
            </div>
          </li>
        ))}
      </ul>
      {list.length > 5 && <Button variant="text" size="sm" onClick={() => setAll((x) => !x)}>{all ? 'Arată mai puține' : `Arată toate cele ${list.length}`}</Button>}
    </Section>
  );
}

function Weekdays({ days }) {
  const p = usePlatform();
  const max = Math.max(1, ...days.map((x) => x.n));
  return (
    <ul role="list" aria-label={`${capital(p.uploads)} pe zile`} className="flex items-end gap-2">
      {days.map((x) => (
        <li key={x.day} className="flex flex-1 flex-col items-center gap-1 text-label-sm text-on-surface-variant">
          <span className="tabular-nums text-on-surface">{x.n}</span>
          <span aria-hidden="true" className="flex h-16 w-full items-end justify-center"><span className="w-full max-w-6 rounded-t bg-outline" style={{ height: `${(x.n / max) * 100}%` }} /></span>
          <span aria-hidden="true">{x.day.slice(0, 2)}</span><span className="sr-only">{x.day}</span>
        </li>
      ))}
    </ul>
  );
}

function Notes({ c, prospect, onNote }) {
  const platform = usePlatform();
  const [notes, setNotes] = useState([]);
  const [text, setText] = useState('');
  const [state, setState] = useState({ busy: false, error: '' });
  useEffect(() => setNotes(prospect?.notes || []), [prospect]);
  const submit = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setState({ busy: true, error: '' });
    try {
      const p = await onNote(c, text.trim());
      setNotes(p.notes);
      setText('');
      setState({ busy: false, error: '' });
    } catch (err) {
      setState({ busy: false, error: err.message });
    }
  };
  return (
    <Section title="Notele echipei">
      <ul role="list" className="space-y-1 text-body-sm text-on-surface">
        {notes.map((n) => <li key={n.at}><span className="text-on-surface-variant">{dateTime(n.at)}</span> {n.text}</li>)}
      </ul>
      <form onSubmit={submit} className="mt-2 flex gap-2">
        <label className="min-w-0 flex-1">
          <span className="sr-only">Notă nouă</span>
          <input value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} placeholder="Adaugă o notă…" className="h-9 w-full rounded-lg border border-outline-variant bg-transparent px-3 text-body-md text-on-surface focus:border-primary" />
        </label>
        <Button size="sm" variant="tonal" type="submit" disabled={!text.trim() || state.busy}>Salvează</Button>
      </form>
      {!c.pipeline && <p className="mt-1 text-label-sm text-on-surface-variant">Prima notă adaugă {platform.the} în pipeline.</p>}
      <ErrorLine error={state.error} />
    </Section>
  );
}
