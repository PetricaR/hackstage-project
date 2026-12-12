/**
 * Shows the agent's work on the embedded knowledge-graph page, from the outside: the page's own file
 * is not changed. D3 leaves each node's record on its element (`__data__`), which is all this needs.
 */
const SVG = 'http://www.w3.org/2000/svg';

export const STAGE_CSS = `
html[data-agent] #svg .node{opacity:.13}
html[data-agent] #svg .edge{stroke-opacity:.05}
html[data-agent] #svg .gl{opacity:.35!important}
html[data-agent] .ttl{display:none!important}
html[data-agent] #svg .node:not(.agent) .lbl{display:none!important}
html[data-agent] #svg .node.agent{opacity:1}
#svg .node.agent .dot{stroke:#0b57d0;stroke-width:2.5}
#svg .node.agent.primary .halo{opacity:1;stroke:#0b57d0;stroke-width:3}
#svg .node.agent.conflict .dot,#svg .node.agent.conflict .halo{stroke:#b3261e}
#svg .edge.agent{stroke:#0b57d0;stroke-opacity:.6;stroke-dasharray:5 4}
#svg .edge.agent.conflict{stroke:#b3261e;stroke-opacity:1}
#svg .node.agent-label .lbl{display:block!important}
html[data-agent] #svg .node.agent:not(.agent-label) .lbl{display:none!important}
.agent-cursor{pointer-events:none;transition:transform .32s cubic-bezier(.2,0,0,1)}
.agent-cursor path{fill:#0b57d0;stroke:#fff;stroke-width:1.5}
@media(prefers-reduced-motion:no-preference){
#svg .node.agent .dot{animation:agent-in .7s ease-out}
html[data-agent=scan] #svg .node.agent .halo{opacity:1;stroke:#0b57d0;animation:agent-scan .7s ease-in-out infinite alternate}
#svg .edge.agent{animation:agent-flow .8s linear infinite}
}
@keyframes agent-in{from{stroke-width:18}}
@keyframes agent-scan{to{opacity:.15}}
@keyframes agent-flow{to{stroke-dashoffset:-9}}
`;

const norm = (s) =>
  String(s ?? '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim();

function* strings(value, depth = 0) {
  if (typeof value === 'string') yield value;
  else if (value && typeof value === 'object' && depth < 3) for (const v of Object.values(value)) yield* strings(v, depth + 1);
}

/** Ids of the entities a tool call names in its arguments (by id or by exact name). */
export function namedEntities(args, nodes) {
  const wanted = new Set([...strings(args)].filter((s) => s.length <= 80).map(norm));
  return nodes.filter((n) => wanted.has(norm(n.id)) || wanted.has(norm(n.label))).map((n) => n.id);
}

export function createGraphStage(win) {
  const doc = win.document;
  const $ = (id) => doc.getElementById(id);
  const zoomed = doc.querySelector('#svg > g');
  const els = new Map();
  doc.querySelectorAll('#svg .node').forEach((el) => el.__data__?.id && els.set(el.__data__.id, el));
  const edges = [...doc.querySelectorAll('#svg .edge')].filter((el) => el.__data__?.source);
  const calm = win.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  let timers = [];
  let shown = []; // ids on stage, most important first
  let at = null; // node the cursor stands at
  let cursor = null;
  let rest = null; // reveals what the running step has not reached yet

  const scale = () => $('svg')?.__zoom?.k || 1;
  const later = (fn, ms) => timers.push(win.setTimeout(fn, ms));

  // Labels and cursor keep their size on screen whatever the zoom, as the page does for its own.
  const layout = () => {
    const k = scale();
    const placed = [];
    for (const id of shown) {
      const el = els.get(id);
      const n = el.__data__;
      const w = Math.min(n.label.length, 28) * 6.4;
      const x = n.x * k;
      const y = (n.y + n.r) * k + 4;
      const box = [x - w / 2, y, x + w / 2, y + 13];
      const free = !placed.some((o) => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1]);
      el.classList.toggle('agent-label', free);
      if (!free) continue;
      placed.push(box);
      const text = el.querySelector('.lbl');
      text.setAttribute('font-size', 11 / k);
      text.setAttribute('stroke-width', 3.5 / k);
      text.setAttribute('y', n.r + 12 / k);
    }
    if (cursor && at) cursor.style.transform = `translate(${at.x + at.r * 0.6}px,${at.y - at.r * 0.6}px) scale(${1 / k}) translate(-2px,-22px)`;
  };
  if (zoomed) new win.MutationObserver(() => shown.length && layout()).observe(zoomed, { attributes: true, attributeFilter: ['transform'] });

  const moveCursor = (n) => {
    if (!cursor) {
      cursor = doc.createElementNS(SVG, 'g');
      cursor.setAttribute('class', 'agent-cursor');
      const star = doc.createElementNS(SVG, 'path');
      star.setAttribute('d', 'M12 0C12 7 17 12 24 12C17 12 12 17 12 24C12 17 7 12 0 12C7 12 12 7 12 0Z');
      cursor.append(star);
      zoomed.append(cursor);
    }
    at = n;
  };

  const strip = () => {
    timers.forEach((t) => win.clearTimeout(t));
    timers = [];
    rest = null;
    shown = [];
    doc.querySelectorAll('#svg .agent').forEach((el) => el.classList.remove('agent', 'primary', 'conflict', 'agent-label'));
  };

  /** Back to the plain graph. */
  const clear = () => {
    strip();
    cursor?.remove();
    cursor = null;
    at = null;
    doc.documentElement.removeAttribute('data-agent');
  };

  // The page's own "fit" button frames whatever is visible, so let it see only these nodes for a moment.
  const frame = (ids) => {
    const keep = new Set(ids);
    const was = [...els.values()].map((el) => [el.__data__, el.__data__.vis]);
    was.forEach(([n]) => {
      if (!keep.has(n.id)) n.vis = false;
    });
    $('zFit')?.click();
    was.forEach(([n, vis]) => {
      n.vis = vis;
    });
  };

  /** Ends the running step at once: every node of it on stage, the cursor where it is. */
  const finish = () => {
    timers.forEach((t) => win.clearTimeout(t));
    timers = [];
    rest?.();
    rest = null;
  };

  /** Moves the cursor to a node that is already on stage. */
  const point = (id) => {
    if (!shown.includes(id)) return;
    moveCursor(els.get(id).__data__);
    layout();
  };

  /**
   * Plays one step and returns how long it takes, in ms. With `stops`, the cursor visits those nodes
   * first, `dwell` ms each, calling `onArrive` at every one; the rest then appear around them.
   */
  const show = ({ nodes = [], primary = [], conflicts = [], stops = [] }, { scan = false, dwell = 0, onArrive } = {}) => {
    const lead = new Set(primary);
    const visit = stops?.filter((id) => els.has(id)) || [];
    const ids = [...new Set([...visit, ...primary, ...nodes])].filter((id) => els.has(id));
    if (!ids.length) return 0;
    strip();
    doc.documentElement.setAttribute('data-agent', scan ? 'scan' : 'on');
    if ($('fig')?.dataset.view !== 'map') doc.querySelector('[data-v="map"]')?.click();
    $('back')?.click(); // an open selection would dim the agent's nodes

    const pair = (a, b) => [a, b].sort().join('|');
    const clash = new Set(conflicts.filter((c) => c.pred !== 'HISTORY').map((c) => pair(c.s, c.o)));
    const clashing = new Set(conflicts.filter((c) => c.pred !== 'HISTORY').map((c) => c.s));
    const on = new Set();
    const reveal = (id, i) => {
      if (on.has(id)) return;
      const el = els.get(id);
      el.classList.add('agent');
      el.classList.toggle('primary', lead.has(id) || scan);
      el.classList.toggle('conflict', clashing.has(id));
      on.add(id);
      shown.push(id);
      if (i < (visit.length || ids.length)) moveCursor(el.__data__);
      for (const line of edges) {
        const { source, target } = line.__data__;
        if ((source.id !== id && target.id !== id) || !on.has(source.id) || !on.has(target.id)) continue;
        line.classList.add('agent');
        line.classList.toggle('conflict', clash.has(pair(source.id, target.id)));
      }
      layout();
      if (i < visit.length) onArrive?.(id);
    };

    const settle = 120; // the page re-fits itself when its side panel closes; frame after that
    const gap = calm ? 0 : Math.min(160, Math.max(18, 1600 / ids.length));
    later(() => frame(ids), settle);
    const start = settle + (visit.length ? 650 : 250); // a visited node is read where it stands: let the zoom finish
    const when = (i) => start + Math.min(i, visit.length) * dwell + Math.max(0, i - visit.length) * gap;
    ids.forEach((id, i) => later(() => reveal(id, i), when(i)));
    rest = () => ids.forEach((id) => reveal(id, Infinity));
    return when(ids.length);
  };

  return {
    show,
    clear,
    point,
    finish,
    fitAll: () => $('zFit')?.click(),
    nodes: [...els.values()].map((el) => el.__data__),
  };
}
