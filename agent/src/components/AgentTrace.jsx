import React, { useEffect, useRef } from 'react';
import { CircleAlert, CircleCheck, X } from 'lucide-react';
import { NodeNote } from './NodeNote.jsx';
import { AiMark, IconButton, Spinner, cx } from './ui.jsx';

/**
 * The agent's steps of the last turn, over the graph. A step that touched the graph can be played again.
 * Below them, `note` ({ step, id }) is the node the agent is at: what it found there and what it took from it.
 */
export function AgentTrace({ steps: all, live, currentId, note, onNote, onPlay, onClose, className }) {
  // Bookkeeping calls (notes, status) say nothing about the graph.
  const steps = all.filter((s) => s.graph_focus || s.category !== 'workflow');
  const currentRef = useRef(null);
  useEffect(() => {
    currentRef.current?.scrollIntoView?.({ block: 'nearest' }); // returns a promise in current Chrome: not for React
  }, [currentId, steps.length, Boolean(note)]);
  const running = steps.some((s) => s.status === 'running');
  return (
    <section
      aria-label="Ce face agentul în graf"
      className={cx('absolute flex w-[19rem] max-w-[calc(100%-5.25rem)] flex-col overflow-hidden rounded-xl border border-outline-variant/60 bg-surface shadow-elevation-2', className)}
    >
      <div className="flex h-9 shrink-0 items-center gap-2 pl-3 pr-1">
        <AiMark className="h-4 w-4 shrink-0" animated={live} />
        <h2 className="min-w-0 flex-1 truncate text-label-lg text-on-surface">{live ? 'Agentul lucrează în graf' : 'Ce a făcut agentul în graf'}</h2>
        <IconButton size="sm" icon={X} label="Înapoi la tot graful" onClick={onClose} />
      </div>
      <ol className={cx('scroll-thin max-h-40 overflow-y-auto px-1.5 pb-1.5', note ? 'min-h-[3.5rem]' : 'min-h-0')}>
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
