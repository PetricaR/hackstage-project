/**
 * The radar's prospects drawn over the embedded knowledge-graph page, as graphStage.js does it: from the outside,
 * in a group of its own inside the page's zoomed <g>, so it follows zoom, filters and dragging without the page
 * knowing. A prospect sits beside the graph brands seen in its posts (or its own talent node, when the graph has it),
 * dashed, and is never one of the page's nodes: the graph's search, filters and PageRank do not see it.
 */
const SVG = 'http://www.w3.org/2000/svg';

export const PROSPECT_CSS = `
#svg .pl{pointer-events:none}
#svg .pl-n{pointer-events:all;cursor:pointer;outline:none}
#svg .pl-n circle{fill:#fff;stroke:#a15c00;stroke-width:2;stroke-dasharray:3 2;vector-effect:non-scaling-stroke}
#svg .pl-n.wbt circle{stroke:#146c2e}
#svg .pl-n.done circle{stroke:#79747e}
#svg .pl-n text{fill:#1d1b20;stroke:#fff;paint-order:stroke;stroke-linejoin:round;font-weight:500}
#svg .pl-n:hover circle,#svg .pl-n:focus-visible circle,#svg .pl-n.pl-focus circle{stroke-width:3.5;stroke-dasharray:none}
#svg .pl-e{stroke:#a15c00;stroke-opacity:.55;stroke-dasharray:4 3;vector-effect:non-scaling-stroke;fill:none}
#svg .pl-e.same{stroke:#146c2e;stroke-dasharray:1 3;stroke-width:2}
#svg .pl-e.pl-focus{stroke-opacity:1;stroke-width:2}
html[data-agent] #svg .pl-n:not(.pl-focus),html[data-agent] #svg .pl-e:not(.pl-focus){opacity:.2}
`;

const DONE = new Set(['refuzat', 'nu încă']);
const short = (s) => (s.length > 24 ? `${s.slice(0, 22)}…` : s);

export function createProspectLayer(win, { onOpen } = {}) {
  const doc = win.document;
  const zoomed = doc.querySelector('#svg > g');
  const pageNodes = new Map();
  doc.querySelectorAll('#svg .node').forEach((el) => el.__data__?.id && pageNodes.set(el.__data__.id, el.__data__));
  const nodeGroup = doc.querySelector('#svg .node')?.parentNode;

  const lines = doc.createElementNS(SVG, 'g');
  lines.setAttribute('class', 'pl');
  const dots = doc.createElementNS(SVG, 'g');
  dots.setAttribute('class', 'pl');
  // Lines under the page's nodes, prospects over them.
  let under = nodeGroup;
  while (under && under.parentNode !== zoomed) under = under.parentNode;
  if (zoomed && under) zoomed.insertBefore(lines, under);
  else zoomed?.append(lines);
  zoomed?.append(dots);

  let data = { nodes: [], edges: [] };
  let on = false;
  let focused = null;
  let raf = 0;
  const els = new Map(); // prospect id -> { g, circle, text, lines: [{ el, to }] }

  const scale = () => doc.getElementById('svg')?.__zoom?.k || 1;
  const visible = (n) => n && n.vis !== false && Number.isFinite(n.x);

  const build = () => {
    lines.replaceChildren();
    dots.replaceChildren();
    els.clear();
    for (const p of data.nodes) {
      const g = doc.createElementNS(SVG, 'g');
      g.setAttribute('class', `pl-n${p.wbt ? ' wbt' : ''}${DONE.has(p.status) ? ' done' : ''}`);
      g.setAttribute('tabindex', '0');
      g.setAttribute('role', 'button');
      const seen = data.edges.filter((e) => e.s === p.id && e.pred === 'SEEN_WITH').map((e) => pageNodes.get(e.o)?.label || e.o);
      const what = [
        `${p.name}: prospect ${p.platform === 'instagram' ? 'Instagram' : 'YouTube'}, „${p.status}” în pipeline`,
        p.decision && `Talent Scouting: ${p.decision}`,
        p.talent && `în graf ca ${pageNodes.get(p.talent)?.label || p.talent}`,
        seen.length && `văzut cu ${seen.join(', ')}`,
      ].filter(Boolean).join(' · ');
      g.setAttribute('aria-label', `${what}. Deschide în Talent Scouting.`);
      const title = doc.createElementNS(SVG, 'title');
      title.textContent = what;
      const circle = doc.createElementNS(SVG, 'circle');
      circle.setAttribute('r', '7');
      const text = doc.createElementNS(SVG, 'text');
      text.setAttribute('text-anchor', 'middle');
      text.textContent = short(p.name);
      g.append(title, circle, text);
      const open = (ev) => {
        ev.stopPropagation();
        onOpen?.(p);
      };
      g.addEventListener('click', open);
      g.addEventListener('keydown', (ev) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          open(ev);
        }
      });
      dots.append(g);
      const own = [];
      for (const e of data.edges.filter((x) => x.s === p.id)) {
        const line = doc.createElementNS(SVG, 'line');
        line.setAttribute('class', `pl-e${e.pred === 'SAME_AS' ? ' same' : ''}`);
        lines.append(line);
        own.push({ el: line, to: e.o });
      }
      els.set(p.id, { p, g, text, lines: own });
    }
    place();
  };

  // Each prospect beside what it is tied to, pushed out from the middle of the map, side by side when they share it.
  const place = () => {
    raf = 0;
    if (!on) return;
    const all = [...pageNodes.values()].filter(visible);
    const cx = all.reduce((s, n) => s + n.x, 0) / (all.length || 1);
    const cy = all.reduce((s, n) => s + n.y, 0) / (all.length || 1);
    const k = scale();
    const spots = new Map(); // shared anchors -> how many prospects already there
    const groups = new Map();
    for (const { p } of els.values()) {
      const key = p.anchors.filter((a) => visible(pageNodes.get(a))).join('|');
      groups.set(key, (groups.get(key) || 0) + 1);
    }
    for (const { p, g, text, lines: own } of els.values()) {
      const anchors = p.anchors.map((a) => pageNodes.get(a)).filter(visible);
      if (!anchors.length) {
        g.style.display = 'none';
        own.forEach((l) => (l.el.style.display = 'none'));
        continue;
      }
      const ax = anchors.reduce((s, n) => s + n.x, 0) / anchors.length;
      const ay = anchors.reduce((s, n) => s + n.y, 0) / anchors.length;
      const key = anchors.map((n) => n.id).join('|');
      const i = spots.get(key) || 0;
      spots.set(key, i + 1);
      const of = groups.get(key) || 1;
      const base = Math.atan2(ay - cy, ax - cx) || 0;
      const angle = base + (i - (of - 1) / 2) * 0.55;
      const dist = (anchors.length === 1 ? anchors[0].r : 6) + 22 + 14 * Math.floor(i / 8);
      const x = ax + dist * Math.cos(angle);
      const y = ay + dist * Math.sin(angle);
      g.style.display = '';
      g.setAttribute('transform', `translate(${x},${y})`);
      text.setAttribute('font-size', String(10 / k));
      text.setAttribute('stroke-width', String(3 / k));
      text.setAttribute('y', String(7 + 11 / k));
      for (const l of own) {
        const n = pageNodes.get(l.to);
        l.el.style.display = visible(n) ? '' : 'none';
        if (!visible(n)) continue;
        l.el.setAttribute('x1', x);
        l.el.setAttribute('y1', y);
        l.el.setAttribute('x2', n.x);
        l.el.setAttribute('y2', n.y);
      }
    }
  };
  // Never throws: it runs in the page's observers, and the frame may be gone already (the panel unmounted).
  const later = () => {
    if (raf || !on) return;
    const tick = () => {
      try {
        place();
      } catch {
        raf = 0;
      }
    };
    try {
      raf = (win.requestAnimationFrame ? win.requestAnimationFrame(tick) : win.setTimeout(tick, 16)) || 1;
    } catch {
      raf = 0;
    }
  };
  // The page moves nodes by their transform (layout, dragging) and hides them with a class (filters); zoom changes label size.
  if (nodeGroup) new win.MutationObserver(later).observe(nodeGroup, { subtree: true, attributes: true, attributeFilter: ['transform', 'class'] });
  if (zoomed) new win.MutationObserver(later).observe(zoomed, { attributes: true, attributeFilter: ['transform'] });

  const showMap = () => {
    if (doc.getElementById('fig')?.dataset.view !== 'map') doc.querySelector('[data-v="map"]')?.click();
  };

  const unfocus = () => {
    focused = null;
    doc.querySelectorAll('#svg .pl-focus').forEach((el) => el.classList.remove('pl-focus'));
  };

  return {
    /** { nodes, edges } from /api/graph/prospects. */
    set(next) {
      data = next || { nodes: [], edges: [] };
      build();
      if (focused) this.focus(focused);
    },
    toggle(next) {
      on = next;
      lines.style.display = on ? '' : 'none';
      dots.style.display = on ? '' : 'none';
      if (on) {
        showMap();
        place();
      } else unfocus();
    },
    /** Marks one prospect; returns the page nodes it hangs on (empty: it is not on the map). */
    focus(id) {
      unfocus();
      const it = els.get(id);
      if (!it) return [];
      focused = id;
      it.g.classList.add('pl-focus');
      it.lines.forEach((l) => l.el.classList.add('pl-focus'));
      return [...new Set([...it.p.anchors, ...it.lines.map((l) => l.to)])].filter((a) => pageNodes.has(a));
    },
    unfocus,
    /** Prospects with nothing on the map to stand beside (no graph brand seen, or all filtered out). */
    hidden: () => [...els.values()].filter(({ p }) => !p.anchors.some((a) => visible(pageNodes.get(a)))).length,
  };
}
