import React from 'react';
import { ChevronLeft, ChevronRight, Sparkles } from 'lucide-react';
import { IconButton, cx } from './ui.jsx';

const TYPES = {
  agency: 'Agenție', award: 'Premiu', brand: 'Brand', brand_group: 'Grup', campaign: 'Campanie', category: 'Categorie', company: 'Companie',
  content: 'Conținut', deal: 'Colaborare', event: 'Eveniment', market: 'Piață', person: 'Persoană', song: 'Piesă', talent: 'Talent', topic: 'Subiect',
};

/** Ids of a step's nodes that have a note, in the order the agent visits them. */
function notedNodes(focus) {
  const on = new Set(focus?.nodes);
  return [...new Set([...(focus?.stops || []), ...(focus?.nodes || [])])].filter((id) => on.has(id) && focus.notes?.[id]);
}

/**
 * The node the agent has reached: what it found there, and what it took from it. Part of the steps
 * panel. `stale` means the agent has left for the next step and has not arrived anywhere yet.
 */
export function NodeNote({ step, id, stale, onGo }) {
  const ids = notedNodes(step.graph_focus);
  const at = ids.indexOf(id);
  const note = step.graph_focus?.notes?.[id];
  if (!note) return null;
  return (
    <section
      aria-label={`Ce a găsit agentul la ${note.name}`}
      className={cx('flex min-h-0 flex-col border-t border-outline-variant/60 transition-opacity', stale && 'opacity-50')}
    >
      <div className="flex shrink-0 items-center gap-1 pl-3.5 pr-1 pt-1.5">
        <div className="min-w-0 flex-1">
          <p className="text-label-sm text-on-surface-variant">{TYPES[note.type] || 'Nod'}</p>
          <h3 className="truncate text-label-lg text-on-surface">{note.name}</h3>
        </div>
        <span className="shrink-0 text-body-sm tabular-nums text-on-surface-variant">
          {at + 1} din {ids.length}
        </span>
        <IconButton size="sm" icon={ChevronLeft} label="Nodul anterior" disabled={stale || at <= 0} onClick={() => onGo(ids[at - 1])} />
        <IconButton size="sm" icon={ChevronRight} label="Nodul următor" disabled={stale || at >= ids.length - 1} onClick={() => onGo(ids[at + 1])} />
      </div>
      <div key={id} className="scroll-thin animate-rise-in min-h-0 overflow-y-auto pb-2">
        {note.found.length > 0 && (
          <div className="px-3.5 pt-1.5">
            <h4 className="text-label-sm text-on-surface-variant">A găsit</h4>
            <ul className="mt-0.5 space-y-0.5 text-body-sm text-on-surface">
              {note.found.map((f) => (
                <li key={f} className="line-clamp-2">{f}</li>
              ))}
            </ul>
          </div>
        )}
        {note.insight && (
          <div className="mx-2 mt-2 rounded-lg bg-secondary-container/60 px-1.5 py-2">
            <h4 className="flex items-center gap-1 text-label-sm text-on-surface-variant">
              <Sparkles aria-hidden="true" className="h-3 w-3 text-primary" />A preluat
            </h4>
            <p className="mt-0.5 line-clamp-3 text-label-md text-on-surface">{note.insight}</p>
          </div>
        )}
      </div>
    </section>
  );
}
