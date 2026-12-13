import React, { useEffect, useRef } from 'react';
import { ChevronsLeft, CircleAlert, CircleCheck, Radar, UserRound, X } from 'lucide-react';
import { NodeNote } from './NodeNote.jsx';
import { AiMark, IconButton, Spinner, cx } from './ui.jsx';

/**
 * The agent's steps of the last turn, over the graph. A step that touched the graph can be played again.
 * Below them, `note` ({ step, id }) is the node the agent is at: what it found there and what it took from it.
 */
export function AgentTrace({ steps: all, live, currentId, note, onNote, onPlay, onClose, onCollapse, talents, channels, onTalent, onChannel, className }) {
  // Bookkeeping calls (notes, status) say nothing about the graph.
  const steps = all.filter((s) => s.graph_focus || s.category !== 'workflow');
  const currentRef = useRef(null);
  useEffect(() => {
    currentRef.current?.scrollIntoView?.({ block: 'nearest' }); // returns a promise in current Chrome: not for React
  }, [currentId, steps.length, Boolean(note)]);
  const running = steps.some((s) => s.status === 'running');
  const done = steps.filter((s) => s.status !== 'running').length;
  const talentHits = (talents || []).filter((t) => t.id && !t.excluded).slice(0, 8);
  const channelHits = (channels || []).slice(0, 6);
  const hasResults = !live && (talentHits.length > 0 || channelHits.length > 0);
  return (
    <section
      aria-label="Traseul agentului"
      className={cx('absolute flex w-[19rem] max-w-[calc(100%-5.25rem)] flex-col overflow-hidden rounded-xl border border-outline-variant/60 bg-surface shadow-elevation-2', className)}
    >
      <div className="flex h-9 shrink-0 items-center gap-2 pl-3 pr-1">
        <AiMark className="h-4 w-4 shrink-0" animated={live} />
        <h2 className="min-w-0 flex-1 truncate text-label-lg text-on-surface">{live ? 'Agentul lucrează în graf' : 'Traseul agentului'}</h2>
        {steps.length > 0 && (
          <span className="shrink-0 text-label-md tabular-nums text-on-surface-variant">
            {live ? `pas ${Math.min(done + (running ? 1 : 0), steps.length)} din ${steps.length}` : (steps.length === 1 ? '1 pas' : `${steps.length} pași`)}
          </span>
        )}
        {onCollapse && <IconButton size="sm" icon={ChevronsLeft} label="Strânge traseul" onClick={onCollapse} />}
        <IconButton size="sm" icon={X} label="Înapoi la tot graful" onClick={onClose} />
      </div>
      {hasResults && (
        <div aria-label="Rezultatele răspunsului" role="group" className="shrink-0 border-b border-outline-variant/60 px-3 pb-2">
          <p className="mb-1 text-label-md text-on-surface-variant">Rezultatele răspunsului</p>
          <ul role="list" className="flex flex-wrap gap-1">
            {talentHits.map((t) => (
              <li key={t.id}>
                <button type="button" onClick={() => onTalent?.(t.id)} data-tooltip="Arată în graf"
                  className="inline-flex h-7 max-w-[11rem] items-center gap-1 rounded-full border border-outline-variant px-2 text-label-md text-on-surface hover:bg-on-surface/8">
                  <UserRound aria-hidden="true" className="h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="truncate">{t.name}</span>
                </button>
              </li>
            ))}
            {channelHits.map((c) => (
              <li key={c.channel_id}>
                <button type="button" onClick={() => onChannel?.(c.channel_id, ...(c.platform ? [c.platform] : []))} data-tooltip={`Deschide în Talent Scouting ${c.platform === 'instagram' ? 'Instagram' : 'YouTube'}`}
                  className="inline-flex h-7 max-w-[11rem] items-center gap-1 rounded-full border border-outline-variant px-2 text-label-md text-on-surface hover:bg-on-surface/8">
                  <Radar aria-hidden="true" className="h-3.5 w-3.5 shrink-0 text-primary" />
                  <span className="truncate">{c.name}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      <ol className={cx('scroll-thin max-h-40 overflow-y-auto px-1.5 pb-1.5 [@container(min-width:900px)]:max-h-none [@container(min-width:900px)]:flex-1', note ? 'min-h-[3.5rem]' : 'min-h-0')}>
        {steps.map((s) => {
          const n = s.graph_focus?.nodes?.length || 0;
          const playable = n > 0;
          return (
            <li key={s.id}>
              <button
                type="button"
                ref={currentId === s.id ? currentRef : undefined}
                disabled={!playable}
                aria-current={currentId === s.id ? 'step' : undefined}
                onClick={() => onPlay(s)}
                className={cx(
                  'flex w-full items-start gap-2 rounded-lg px-1.5 py-1.5 text-left enabled:hover:bg-on-surface/8',
                  currentId === s.id && 'bg-secondary-container/60'
                )}
              >
                <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center">
                  {s.status === 'running' ? (
                    <Spinner className="h-4 w-4 text-primary" />
                  ) : s.status === 'error' ? (
                    <CircleAlert aria-hidden="true" className="h-4 w-4 text-error" />
                  ) : (
                    <CircleCheck aria-hidden="true" className="h-4 w-4 text-success" />
                  )}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-label-lg text-on-surface">{s.graph_focus?.label || s.label || s.name}</span>
                  <span className="block truncate text-body-sm text-on-surface-variant">
                    {s.status === 'running'
                      ? 'caută în graf…'
                      : [playable ? (n === 1 ? '1 nod' : `${n} noduri`) : null, s.summary].filter(Boolean).join(' · ') || 'fără noduri în graf'}
                  </span>
                </span>
              </button>
            </li>
          );
        })}
        {live && !running && (
          <li className="flex items-center gap-2 px-1.5 py-1.5 text-body-sm text-on-surface-variant">
            <Spinner className="h-4 w-4 text-primary" />
            {steps.length ? 'Analizează ce a găsit…' : 'Se gândește…'}
          </li>
        )}
      </ol>
      {note && <NodeNote step={note.step} id={note.id} stale={note.step.id !== currentId} onGo={onNote} />}
    </section>
  );
}
