import React, { memo, useEffect, useRef } from 'react';
import { ExternalLink, MessageSquarePlus } from 'lucide-react';
import { IconButton, cx } from '../ui.jsx';
import { compact, formatLabel, isShortFormat, num, onInteractions, pct, score100, usePlatform, versusTier } from './format.js';
import { Avatar, ChecksSummary, Decision, PipelineSelect, Spark, Stat, Trend, rangeNote } from './parts.jsx';

/** One channel: who it is, the verdict and why, four figures, what needs a look. The rest is one click away. */
export const ChannelCard = memo(function ChannelCard({ c, benchmark, statuses, onOpen, onSave, onAsk, compared, onCompare, compareFull, highlighted }) {
  const ref = useRef(null);
  const p = usePlatform();
  useEffect(() => {
    if (highlighted) ref.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
  }, [highlighted]);
  const { growth: g = {}, performance: perf = {}, stats: st = {}, checks = {} } = c;
  const agency = checks.agency || {};
  const isShorts = isShortFormat(c);
  const feed = onInteractions(c);
  const formula = `(Like-uri + comentarii) / ${feed ? p.subsLow : 'vizualizări'}`;
  return (
    <article ref={ref} data-channel={c.channel_id}
      className={cx('relative flex flex-col gap-3 rounded-2xl border bg-surface p-4 transition-[border-color,box-shadow] duration-200 ease-standard hover:border-outline hover:shadow-elevation-1',
        highlighted ? 'border-primary' : 'border-outline-variant/70')}>
      <div className="flex items-center gap-3">
        <Avatar src={c.avatar} />
        <div className="min-w-0 flex-1">
          <h4 className="truncate text-title-sm text-on-surface">
            {/* The whole card opens the channel; the buttons below sit above this layer. */}
            <button type="button" onClick={() => onOpen(c)} className="max-w-full truncate text-left after:absolute after:inset-0 after:rounded-2xl hover:text-primary">
              {c.name}
            </button>
          </h4>
          <p className="truncate text-body-sm text-on-surface-variant">
            {[c.handle, formatLabel(c, p)].filter(Boolean).join(' · ')}
          </p>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-0.5">
          <Decision rec={c.recommendation} />
          <span className="text-label-sm text-on-surface-variant">scor {score100(c.score)}/100</span>
        </div>
      </div>
      <p className="text-body-sm text-on-surface">{c.recommendation?.reason}</p>
      <dl className="grid grid-cols-4 gap-2">
        <Stat label={p.subs} value={c.subs == null ? 'ascunși' : compact(c.subs)} note={st.subs_change ? `${st.subs_change.diff >= 0 ? '+' : ''}${num(st.subs_change.diff)} / ${st.subs_change.days} z` : null} />
        <Stat label={feed ? 'Int. tipice' : 'Viz. tipice'} value={compact(feed ? perf.interactions_median : perf.views_median)} note={rangeNote(st)}
          tooltip={`Mediana ${feed ? 'interacțiunilor (like-uri + comentarii)' : 'vizualizărilor'} pe ultimele ${p.uploads}; dedesubt, intervalul în care intră jumătate dintre ele`} />
        <Stat label="Trend" value={<Trend ratio={g.ratio} />} tooltip={`Mediana ultimelor 10 ${p.uploads} față de cele 10 dinainte`} />
        <Stat label="Engagement" value={pct(perf.engagement)} note={feed ? null : versusTier(perf.engagement, benchmark?.engagement)}
          tooltip={benchmark && !feed ? `${formula}. Mediana pentru ${p.many} de aceeași mărime: ${pct(benchmark.engagement)}` : formula} />
      </dl>
      <Spark values={st.spark} short={isShorts} />
      <div className="space-y-0.5">
        <ChecksSummary checks={checks} />
        {agency.label && (
          <p className={cx('text-body-sm', ['competitor', 'wbt', 'possible'].includes(agency.status) ? 'font-medium text-on-surface' : 'text-on-surface-variant')}>
            Agenție: {agency.label}
          </p>
        )}
        {c.conflict?.length > 0 && <p className="text-body-sm text-error">Conflict: {c.conflict.map((b) => b.brand).join(', ')}</p>}
        {c.brands?.length > 0 && <p className="truncate text-body-sm text-on-surface-variant">A lucrat cu {c.brands.map((b) => b.name).join(', ')}</p>}
      </div>
      <div className="relative z-10 mt-auto flex items-center gap-1">
        <PipelineSelect c={c} statuses={statuses} onSave={onSave} />
        {onCompare && (
          <label className={cx('inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-full px-2 text-label-md text-on-surface-variant hover:bg-on-surface/8', compareFull && !compared && 'opacity-40')}>
            <input type="checkbox" checked={Boolean(compared)} disabled={compareFull && !compared} onChange={() => onCompare(c.channel_id)} className="h-4 w-4 accent-primary"
              aria-label={`Compară „${c.name}”`} />
            Compară
          </label>
        )}
        <div className="ml-auto flex">
          <IconButton size="sm" icon={MessageSquarePlus} label={`Întreabă agentul despre „${c.name}”`} onClick={() => onAsk(c)} />
          <a href={c.url} target="_blank" rel="noopener noreferrer" data-tooltip={`Deschide pe ${p.name}`} aria-label={`Deschide „${c.name}” pe ${p.name}`}
            className="inline-flex h-8 w-8 items-center justify-center rounded-full text-on-surface-variant hover:bg-on-surface/8">
            <ExternalLink aria-hidden="true" className="h-[18px] w-[18px]" />
          </a>
        </div>
      </div>
    </article>
  );
});
