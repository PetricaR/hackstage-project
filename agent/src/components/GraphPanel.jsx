import React, { useEffect, useRef, useState } from 'react';
import { ExternalLink, Info, SlidersHorizontal, X } from 'lucide-react';
import { IconButton, Spinner, cx } from './ui.jsx';

// The talent knowledge-graph page (graph/data/wbt/kg_bq/index.html), served by the backend as is.
export const GRAPH_URL = '/graph/kg/';

// The page is a three-column tool of its own. Beside the chat only the canvas stays in the layout; its
// controls and inspector become cards beside it (over it when there is no room). Added to the embedded document from here: the file is unchanged.
const EMBED_CSS = `
.app{display:block!important;position:relative;height:100vh!important;min-height:0!important;overflow:hidden}
.canvas{height:100%!important;min-height:0!important}
.side,.insp{position:absolute!important;top:64px;bottom:16px;z-index:5;border:1px solid var(--line)!important;border-radius:12px;background:#fff!important;box-shadow:0 8px 28px rgba(0,0,0,.12)}
.side{left:68px;top:16px;width:236px}
.insp{right:16px;width:min(320px,calc(100% - 32px))}
html:not([data-filters]) .side{display:none!important}
html:not([data-overview]) .insp:not(:has(#back)){display:none!important}
@media(min-width:900px){
.cols{overflow-x:hidden}
html[data-filters] .canvas{margin-left:304px}
html[data-overview] .canvas,.app:has(#back) .canvas{margin-right:336px}
html[data-overview] .insp,.app:has(#back) .insp{top:16px}
}
@media(max-width:600px){.ctitle{padding-right:170px}.ctitle p{display:none}.ttl p,.ttl .eng{display:none}.ttl{max-width:45%}}
`;

/**
 * The knowledge graph: the main area on desktop, a drawer on small screens. The agent steers it
 * through the page's own deep link (`#<entity id>` selects that entity and lights its neighbourhood).
 */
export function GraphPanel({ mode, onClose, focus, onSelect }) {
  const frameRef = useRef(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;
  const steeredRef = useRef(''); // the entity the agent is selecting, so it is not taken for a click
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
    // The page records every selection with history.replaceState, which fires no event: listen there.
    const { history, location } = frameRef.current.contentWindow;
    const replaceState = history.replaceState.bind(history);
    history.replaceState = (...args) => {
      replaceState(...args);
      const id = decodeURIComponent(location.hash.slice(1));
      const steered = id && id === steeredRef.current;
      steeredRef.current = '';
      const label = doc.querySelector('#insp .nm')?.textContent.trim() || id;
      onSelectRef.current?.(id && !steered ? { id, label } : null);
    };
    if (target && decodeURIComponent(location.hash.slice(1)) !== target) steer(target);
    setStatus('ready');
  };

  const steer = (id) => {
    const frame = frameRef.current;
    // Same origin: change only the hash, so the page selects without reloading.
    if (!frame?.contentWindow || decodeURIComponent(frame.contentWindow.location.hash.slice(1)) === id) return;
    steeredRef.current = id;
    frame.contentWindow.location.hash = `#${encodeURIComponent(id)}`;
  };

  // Before the page has loaded, handleLoad does this.
  useEffect(() => {
    if (target && status === 'ready') steer(target);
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
      <div className="absolute bottom-4 left-4 flex flex-col gap-0.5 rounded-xl border border-outline-variant/60 bg-surface p-1 shadow-elevation-1">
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
