import React, { useEffect, useRef, useState } from 'react';
import { BookOpen, Radar, Share2 } from 'lucide-react';
import { DossierPanel } from './DossierPanel.jsx';
import { GraphPanel } from './GraphPanel.jsx';
import { YoutubeRadar } from './YoutubeRadar.jsx';
import { cx } from './ui.jsx';

// The right side's tabs. A new tab is one entry here and one block in the body below.
export const TABS = [
  { id: 'graph', label: 'Graf', icon: Share2 },
  { id: 'radar', label: 'Radar YouTube', icon: Radar },
  { id: 'dossier', label: 'Dosar', icon: BookOpen },
];

/**
 * The right side: the knowledge graph and the YouTube radar. Both stay mounted, so switching tabs keeps
 * the graph page (an iframe) and a radar search as they were.
 *
 * `radar` is the radar result of the agent's last turn ({ key, data }); `talents` its talent cards.
 * `onAsk(text)` puts a question in the composer.
 */
export function RightPanel({ mode, trace, onSelect, onClose, radar, talents, dossier, onAsk, onNotify }) {
  const [tab, setTab] = useState('graph');
  const [unseen, setUnseen] = useState(false);
  const [focusChannel, setFocusChannel] = useState(null);
  const [focusNode, setFocusNode] = useState(null);
  const lastDossier = useRef(dossier?.key);
  const lastKey = useRef(radar?.key);
  const tabRefs = useRef({});

  useEffect(() => {
    if (!radar?.key || radar.key === lastKey.current) return;
    lastKey.current = radar.key;
    if (tab !== 'radar') setUnseen(true); // the agent found channels: a dot, not a jump away from the graph
  }, [radar?.key]);

  useEffect(() => {
    if (!dossier?.key || dossier.key === lastDossier.current) return;
    lastDossier.current = dossier.key;
    setTab('dossier'); // the user asked for the dossier: show it
  }, [dossier?.key]);

  const open = (id) => {
    setTab(id);
    if (id === 'radar') setUnseen(false);
  };
  const openChannel = (cid) => {
    setFocusChannel(cid);
    open('radar');
  };
  const showOnGraph = (id) => {
    setFocusNode((f) => ({ id, n: (f?.n || 0) + 1 }));
    open('graph');
  };
  const onKeyDown = (e) => {
    const i = TABS.findIndex((t) => t.id === tab);
    const next = e.key === 'ArrowRight' ? TABS[(i + 1) % TABS.length] : e.key === 'ArrowLeft' ? TABS[(i - 1 + TABS.length) % TABS.length] : null;
    if (!next) return;
    e.preventDefault();
    open(next.id);
    tabRefs.current[next.id]?.focus();
  };

  const isModal = mode === 'modal';
  return (
    <div className={cx('flex h-full min-h-0 flex-col bg-surface', !isModal && 'min-w-0 flex-1 border-l border-outline-variant/60')}>
      <div role="tablist" aria-label="Panoul din dreapta" onKeyDown={onKeyDown} className="flex h-12 shrink-0 items-end gap-1 border-b border-outline-variant/60 px-3">
        {TABS.map((t) => (
          <button
            key={t.id}
            ref={(el) => (tabRefs.current[t.id] = el)}
            type="button"
            role="tab"
            id={`rp-tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`rp-panel-${t.id}`}
            tabIndex={tab === t.id ? 0 : -1}
            onClick={() => open(t.id)}
            className={cx(
              'relative inline-flex h-11 items-center gap-2 px-3 text-label-lg transition-colors',
              tab === t.id ? 'text-primary' : 'text-on-surface-variant hover:text-on-surface'
            )}
          >
            <t.icon aria-hidden="true" className="h-[18px] w-[18px]" />
            {t.label}
            {t.id === 'radar' && unseen && (
              <span className="h-2 w-2 rounded-full bg-error">
                <span className="sr-only"> (rezultate noi de la agent)</span>
              </span>
            )}
            {tab === t.id && <span aria-hidden="true" className="absolute inset-x-2 bottom-0 h-[3px] rounded-t-full bg-primary" />}
          </button>
        ))}
      </div>
      <div role="tabpanel" id="rp-panel-graph" aria-labelledby="rp-tab-graph" hidden={tab !== 'graph'} className="relative min-h-0 flex-1">
        <GraphPanel mode={mode} onSelect={onSelect} onClose={onClose} trace={trace} talents={talents} radar={radar?.data} onOpenChannel={openChannel} focusNode={focusNode} />
      </div>
      <div role="tabpanel" id="rp-panel-radar" aria-labelledby="rp-tab-radar" hidden={tab !== 'radar'} className="min-h-0 flex-1">
        <YoutubeRadar agentResult={radar?.data} focusChannel={focusChannel} onAsk={onAsk} onNotify={onNotify} />
      </div>
      <div role="tabpanel" id="rp-panel-dossier" aria-labelledby="rp-tab-dossier" hidden={tab !== 'dossier'} className="min-h-0 flex-1">
        <DossierPanel dossier={dossier} onFocusNode={showOnGraph} />
      </div>
    </div>
  );
}
