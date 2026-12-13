import React, { useCallback, useEffect, useRef, useState } from 'react';
import { BellRing, Search, ShieldAlert, Workflow } from 'lucide-react';
import { fetchProspects, fetchRadarMeta, saveProspect, searchRadar } from '../../lib/api.js';
import { ChannelDetail } from './ChannelDetail.jsx';
import { CompareView } from './CompareView.jsx';
import { Changes, RosterAudit } from './Monitoring.jsx';
import { Pipeline } from './Pipeline.jsx';
import { EMPTY_FORM, MAX_COMPARE, SearchView } from './SearchView.jsx';
import { PLATFORMS, PlatformContext, addRecent, prospectBody, readRecent } from './format.js';
import { Notice, useAsync } from './parts.jsx';
import { cx } from '../ui.jsx';

const VIEWS = [
  { id: 'search', label: 'Descoperă', icon: Search, back: 'Înapoi la rezultate' },
  { id: 'pipeline', label: 'Pipeline', icon: Workflow, back: 'Înapoi la pipeline' },
  { id: 'changes', label: 'Ce s-a schimbat', icon: BellRing, back: 'Înapoi la schimbări' },
  { id: 'roster', label: 'Rosterul nostru', icon: ShieldAlert, back: 'Înapoi la roster' },
];
const ASK = {
  contact: (c, p) => `Scrie un prim mesaj scurt de contact, în română, pentru ${p.the} ${p.name} ${c.name} (${p.id}:${c.channel_id}), din partea WBT: `,
  question: (c, p) => `Despre ${p.the} ${p.name} ${c.name} (${p.id}:${c.channel_id}): `,
};
// What was asked, without the defaults: the label and the key of a recent search.
const asked = (form) => Object.fromEntries(Object.entries(form).filter(([k, v]) => v !== '' && v !== EMPTY_FORM[k]));

/**
 * The "Talent Scouting YouTube" and "Talent Scouting Instagram" tabs, one component each, with their own state: discover channels, open one, compare, and follow them in the pipeline.
 *
 * `agentResult` is the radar result of the agent's last turn; `focusChannel` scrolls to one card; `openRequest` ({ ref, n }) opens one channel's page.
 * `onShowOnGraph(channelId)` points at a saved channel on the graph's prospect layer; `onPipelineChange()` follows every save. `onAsk(text)` puts a question
 * in the composer. A channel page covers the list, which stays mounted: going back finds it as it was.
 */
export function CreatorRadar({ platform = 'youtube', agentResult, focusChannel, openRequest, onAsk, onNotify, onShowOnGraph, onPipelineChange }) {
  const site = PLATFORMS[platform];
  const [view, setView] = useState('search');
  const [target, setTarget] = useState(null); // the open channel: { ref, card?, benchmark?, mode, category, brand }
  const [comparing, setComparing] = useState(false);
  const [compared, setCompared] = useState([]);
  const [meta, setMeta] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [result, setResult] = useState(null);
  const [fromAgent, setFromAgent] = useState(false);
  const [progress, setProgress] = useState(null);
  const [recent, setRecent] = useState(() => readRecent(site));
  const [search, runSearch] = useAsync();
  const [pipeline, setPipeline] = useState({ data: null, error: '' });
  const abortRef = useRef(null);

  const loadPipeline = useCallback(() => fetchProspects(platform).then((data) => setPipeline({ data, error: '' })).catch((e) => setPipeline((p) => ({ ...p, error: e.message }))), []);
  useEffect(() => {
    fetchRadarMeta(platform).then(setMeta).catch(() => setMeta({ statuses: [], categories: [], tiers: [] }));
    loadPipeline();
    return () => abortRef.current?.abort();
  }, []);

  const showResult = (res, agent) => {
    setResult(res);
    setFromAgent(agent);
    setCompared([]);
    setComparing(false);
  };
  const go = (id) => {
    setView(id);
    setTarget(null);
    setComparing(false);
    if (id === 'pipeline') loadPipeline(); // the agent can move channels too
  };
  useEffect(() => {
    if (agentResult) {
      showResult(agentResult, true);
      go('search');
    }
  }, [agentResult]);
  useEffect(() => {
    if (focusChannel) go('search');
  }, [focusChannel]);
  useEffect(() => {
    if (openRequest?.ref) setTarget({ ref: openRequest.ref });
  }, [openRequest?.n]);

  const onSearch = async (next) => {
    setForm(next);
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setProgress(null);
    const params = { ...next, query: next.query.trim().slice(0, 80), brand: next.mode === 'casting' ? next.brand : '' };
    const res = await runSearch(() => searchRadar(params, { platform, signal: ctrl.signal, onProgress: setProgress }));
    if (!res) return;
    showResult(res, false);
    setRecent(addRecent(asked(params), res.candidates.length, site));
    setMeta((m) => (m ? { ...m, units_today: res.units_today } : m));
  };

  const context = { mode: result?.mode, category: result?.category, brand: result?.brand?.name };
  const openCard = (c) => setTarget({ ref: c.channel_id, card: c, benchmark: result?.benchmarks?.[c.tier], ...context });
  const openRef = (ref) => setTarget({ ref, mode: form.mode });

  // Every change of status or note goes through here, so the card, the open channel and the pipeline agree.
  const save = async (c, body) => {
    const p = await saveProspect(c.channel_id, { mode: result?.mode, ...(c.recommendation ? prospectBody(c) : {}), ...body }, platform);
    const mark = { status: p.status, notes: p.notes.length };
    setResult((r) => r && { ...r, candidates: r.candidates.map((x) => (x.channel_id === c.channel_id ? { ...x, pipeline: mark } : x)) });
    loadPipeline();
    onPipelineChange?.();
    return p;
  };
  const onSave = async (c, status) => {
    try {
      const p = await save(c, { status });
      onNotify?.(`„${c.name || c.channel_id}” e acum „${p.status}” în pipeline.`);
    } catch (e) {
      onNotify?.(e.message);
    }
  };
  const onRowNote = (c, note) => save(c, { note }).catch((e) => {
    onNotify?.(e.message);
    return null;
  });
  // Saves this read first (the brands it saw, the graph talent it matched): a channel saved before is placed by today's posts.
  const showOnGraph = async (c) => {
    try {
      await save(c, {});
    } catch (e) {
      onNotify?.(e.message);
    }
    onShowOnGraph(c.channel_id);
  };
  const ask = (c, kind = 'question') => onAsk?.(ASK[kind](c, site));
  const toggleCompare = (id) => setCompared((x) => (x.includes(id) ? x.filter((y) => y !== id) : x.length < MAX_COMPARE ? [...x, id] : x));

  const statuses = meta?.statuses || [];
  const prospects = pipeline.data?.prospects || [];
  const openId = target && (target.card?.channel_id || target.id || target.ref);
  const openProspect = prospects.find((p) => p.channel_id === openId);
  const chosen = compared.map((id) => result?.candidates.find((c) => c.channel_id === id)).filter(Boolean);
  const showCompare = !target && comparing && chosen.length > 0 && view === 'search';
  const used = meta?.units_budget ? (meta.units_today || 0) / meta.units_budget : null;

  return (
    <PlatformContext.Provider value={site}>
    <section aria-label={site.title} className="flex h-full min-h-0 flex-col bg-surface">
      <nav aria-label="Vederi Talent Scouting" className="flex shrink-0 items-center gap-1 overflow-x-auto border-b border-outline-variant/60 px-3 py-2">
        {VIEWS.map((v) => (
          <button key={v.id} type="button" aria-current={view === v.id ? 'page' : undefined} onClick={() => go(v.id)}
            className={cx('inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-3 text-label-lg transition-colors',
              view === v.id ? 'bg-secondary-container text-on-secondary-container' : 'text-on-surface-variant hover:bg-on-surface/8')}>
            <v.icon aria-hidden="true" className="h-4 w-4" />
            {v.label}{' '}
            {v.id === 'pipeline' && prospects.length > 0 && <span className="opacity-70">{prospects.length}</span>}
          </button>
        ))}
        {used != null && (
          <span className={cx('ml-auto shrink-0 pl-3 text-label-md', used > 0.85 ? 'text-error' : 'text-on-surface-variant')}
            data-tooltip={site.limitHint(meta)}>
            {site.limit} {Math.round(used * 100)}%
          </span>
        )}
      </nav>

      {target && (
        <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-4 py-3">
          <ChannelDetail key={target.ref} target={target} pipeline={openProspect && { status: openProspect.status, notes: openProspect.notes.length }} statuses={statuses}
            onBack={() => setTarget(null)} backLabel={view === 'search' && !result ? 'Înapoi la căutare' : VIEWS.find((v) => v.id === view).back} onSave={onSave} onNote={(c, note) => save(c, { note })} onAsk={ask} onNotify={onNotify}
            brands={meta?.brands} onShowOnGraph={onShowOnGraph && showOnGraph}
            onLoaded={(r) => {
              setTarget((t) => t && { ...t, id: r.candidate.channel_id });
              setMeta((m) => (m ? { ...m, units_today: r.units_today } : m));
            }} />
        </div>
      )}
      <div className={cx('scroll-thin min-h-0 flex-1 overflow-y-auto px-4 py-3', target && 'hidden')}>
        {meta && meta.key_configured === false && <Notice>{site.missingKey}</Notice>}
        {showCompare && <CompareView channels={chosen} onBack={() => setComparing(false)} onRemove={toggleCompare} onOpen={openCard} />}
        <div className={cx((view !== 'search' || showCompare) && 'hidden')}>
          <SearchView {...{ meta, form, setForm, search, progress, result, fromAgent, recent, onSearch, onSave, compared, focusChannel }} onAsk={ask} onOpen={openCard} onOpenRef={openRef}
            onCancel={() => abortRef.current?.abort()} onCompare={toggleCompare} onClearCompare={() => setCompared([])} onShowCompare={() => setComparing(true)} />
        </div>
        {view === 'pipeline' && <Pipeline data={pipeline.data} error={pipeline.error} statuses={statuses} onMove={onSave} onNote={onRowNote} onOpen={(p) => setTarget({ ref: p.channel_id, mode: p.mode })} onDiscover={() => go('search')} />}
        {view === 'changes' && <Changes onOpen={(c) => setTarget({ ref: c.channel_id })} onRescanned={loadPipeline} />}
        {/* The audit reads the whole roster: it stays mounted so its answer is not lost on the way to a channel. */}
        <div className={cx(view !== 'roster' && 'hidden')}><RosterAudit onAsk={onAsk} onOpen={(t) => setTarget({ ref: t.channel_id })} /></div>
      </div>
    </section>
    </PlatformContext.Provider>
  );
}
