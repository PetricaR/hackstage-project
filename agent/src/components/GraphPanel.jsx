import React, { useEffect, useRef, useState } from 'react';
import { ExternalLink, Info, SlidersHorizontal, X } from 'lucide-react';
import { IconButton, Spinner, cx } from './ui.jsx';

// The talent knowledge-graph page (graph/data/wbt/kg_bq/index.html), served by the backend as is.
export const GRAPH_URL = '/graph/kg/';

// The page is a three-column tool of its own. Beside the chat only the canvas stays in the layout; its
// controls and inspector float over it. Added to the embedded document from here: the file is unchanged.
const EMBED_CSS = `
.app{display:block!important;position:relative;height:100vh!important;min-height:0!important;overflow:hidden}
.canvas{height:100%!important;min-height:0!important}
.side,.insp{position:absolute!important;top:64px;bottom:16px;z-index:5;border:1px solid var(--line)!important;border-radius:12px;background:#fff!important;box-shadow:0 8px 28px rgba(0,0,0,.12)}
.side{left:16px;top:16px;bottom:68px;width:264px}
.insp{right:16px;width:min(360px,calc(100% - 32px))}
html:not([data-filters]) .side{display:none!important}
html:not([data-overview]) .insp:not(:has(#back)){display:none!important}
`;

/**
 * The knowledge graph: the main area on desktop, a drawer on small screens. The agent steers it
 * through the page's own deep link (`#<entity id>` selects that entity and lights its neighbourhood).
 */
export function GraphPanel({ mode, onClose, focus, stats }) {
  const frameRef = useRef(null);
  const [panels, setPanels] = useState({ filters: false, overview: false });
  const [status, setStatus] = useState('loading'); // loading | ready | error
  const isModal = mode === 'modal';
  const target = focus?.select || focus?.nodes?.[0] || '';

  const applyPanels = (next) => {
    const root = frameRef.current?.contentDocument?.documentElement;
    root?.toggleAttribute('data-filters', next.filters);
    root?.toggleAttribute('data-overview', next.overview);
  };
  const toggle = (key) => {
    const next = { ...panels, [key]: !panels[key] };
    setPanels(next);
    applyPanels(next);
  };

  const handleLoad = () => {
    const doc = frameRef.current?.contentDocument;
    if (!doc?.querySelector('.app')) {
      setStatus('error'); // not the graph page: the backend is down or the file is missing
      return;
    }
    const style = doc.createElement('style');
    style.textContent = EMBED_CSS;
    doc.head.append(style);
    applyPanels(panels);
    setStatus('ready');
  };

  useEffect(() => {
    const frame = frameRef.current;
    if (!frame || !target) return;
    const hash = `#${encodeURIComponent(target)}`;
    try {
      // Same origin: change only the hash, so the page selects without reloading.
      if (frame.contentWindow.location.hash !== hash) frame.contentWindow.location.hash = hash;
    } catch {
      frame.src = `${GRAPH_URL}${hash}`;
    }
  }, [target, focus?.seq]);

  const Root = isModal ? 'div' : 'section';

  return (
    <Root aria-label="Graful de cunoștințe WBT" className={cx('relative h-full min-h-0 bg-white', !isModal && 'min-w-0 flex-1')}>
      <iframe
        ref={frameRef}
        title="Graful de cunoștințe WBT"
        src={GRAPH_URL}
        onLoad={handleLoad}
        className={cx('block h-full w-full border-0 bg-white', status !== 'ready' && 'invisible')}
      />
      {status !== 'ready' && (
        <div role="status" className="absolute inset-0 flex items-center justify-center gap-3 bg-surface p-6 text-center text-body-md text-on-surface-variant">
          {status === 'loading' && <Spinner className="h-5 w-5 text-primary" />}
          {status === 'loading' ? 'Se încarcă graful…' : 'Graful nu s-a putut încărca. Verifică dacă backend-ul WBT rulează, apoi reîncarcă pagina.'}
        </div>
      )}
      <div className="absolute bottom-4 left-4 flex h-10 max-w-[calc(100%-2rem)] items-center gap-0.5 rounded-lg border border-outline-variant/60 bg-surface pl-3 pr-1 shadow-elevation-1">
        <span className="mr-1.5 truncate text-label-lg text-on-surface-variant">
          {focus?.label || (stats ? `${stats.nodes} noduri · ${stats.edges} relații` : 'Graful WBT')}
        </span>
        <IconButton
          size="sm"
          icon={SlidersHorizontal}
          label="Caută și filtrează în graf"
          aria-pressed={panels.filters}
          variant={panels.filters ? 'selected' : 'standard'}
          onClick={() => toggle('filters')}
        />
        <IconButton
          size="sm"
          icon={Info}
          label="Prezentarea grafului"
          aria-pressed={panels.overview}
          variant={panels.overview ? 'selected' : 'standard'}
          onClick={() => toggle('overview')}
        />
        <a
          href={`${GRAPH_URL}${target ? `#${encodeURIComponent(target)}` : ''}`}
          target="_blank"
          rel="noreferrer"
          aria-label="Deschide graful într-un tab nou"
          data-tooltip="Deschide graful într-un tab nou"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-on-surface-variant hover:bg-on-surface/8"
        >
          <ExternalLink aria-hidden="true" className="h-[18px] w-[18px]" />
        </a>
        {isModal && <IconButton size="sm" icon={X} label="Închide graful" onClick={onClose} />}
      </div>
    </Root>
  );
}
