import React from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { GraphPanel } from './GraphPanel.jsx';

const LAYER = {
  nodes: [
    { id: 'prospect:yt:UCa', platform: 'youtube', channel_id: 'UCa', name: 'Gusturi Noi', status: 'de urmărit', anchors: ['brand:avon'] },
    { id: 'prospect:ig:fara', platform: 'instagram', channel_id: 'fara', name: 'Fără branduri', status: 'nou', anchors: [] },
  ],
  edges: [{ s: 'prospect:yt:UCa', o: 'brand:avon', pred: 'SEEN_WITH', year: 2026, videos: 2 }],
  unplaced: 1,
};
vi.mock('../lib/api.js', () => ({ fetchProspectLayer: vi.fn(() => Promise.resolve(LAYER)) }));

const NODES = [
  { id: 'talent:inna', label: 'INNA' },
  { id: 'brand:avon', label: 'Avon' },
  { id: 'brand:lidl', label: 'Lidl' },
];

// Stands in for the graph page: D3 records on the elements, and the page's own select().
function fakePage() {
  const doc = document.implementation.createHTMLDocument();
  doc.body.innerHTML = `<main class="app"><section id="fig" data-view="cols"><button data-v="map"></button><button id="zFit"></button>
    <svg id="svg"><g><line class="edge"></line>${NODES.map(() => '<g class="node"><text class="lbl"></text></g>').join('')}</g></svg></section>
    <aside id="insp"><div class="nm"></div></aside></main>`;
  const records = NODES.map((n, i) => ({ ...n, x: i * 100, y: 0, r: 8, vis: true }));
  doc.querySelectorAll('.node').forEach((el, i) => (el.__data__ = records[i]));
  doc.querySelector('.edge').__data__ = { source: records[0], target: records[1] };
  const win = {
    document: doc,
    MutationObserver,
    setTimeout: (...a) => setTimeout(...a),
    clearTimeout: (...a) => clearTimeout(...a),
    location: { hash: '' },
    history: { replaceState: (_s, _t, url) => (win.location.hash = url.startsWith('#') ? url : '') },
  };
  win.select = (id, label) => {
    doc.querySelector('.nm').textContent = label;
    win.history.replaceState(null, '', id ? `#${encodeURIComponent(id)}` : '/graph/kg/');
  };
  const onStage = () => [...doc.querySelectorAll('.node.agent')].map((el) => el.__data__.id);
  return { doc, win, onStage };
}

function mount(props) {
  const page = fakePage();
  const view = render(<GraphPanel mode="main" {...props} />);
  const frame = screen.getByTitle('Graful de cunoștințe WBT');
  Object.defineProperty(frame, 'contentDocument', { value: page.doc });
  Object.defineProperty(frame, 'contentWindow', { value: page.win });
  fireEvent.load(frame);
  return { ...page, update: (next) => view.rerender(<GraphPanel mode="main" {...props} {...next} />) };
}

const step = (id, extra) => ({ id, name: 'audit_brand', label: 'Audit de comunicare', category: 'audit', args: {}, status: 'done', ...extra });
const wait = (ms) => act(() => vi.advanceTimersByTime(ms));

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  Element.prototype.scrollIntoView = () => Promise.resolve(); // as in current Chrome
});
afterEach(() => {
  vi.useRealTimers();
  delete Element.prototype.scrollIntoView;
});

it("reports the user's selections in the graph", () => {
  const onSelect = vi.fn();
  const { win } = mount({ onSelect });
  act(() => win.select('talent:inna', 'INNA'));
  expect(onSelect).toHaveBeenLastCalledWith({ id: 'talent:inna', label: 'INNA' });
  act(() => win.select('', ''));
  expect(onSelect).toHaveBeenLastCalledWith(null);
});

it('plays the agent steps one after another, and hands the graph back when the user clicks', async () => {
  const { doc, win, onStage, update } = mount({ trace: { id: 't', live: true, steps: [] } });
  expect(screen.getByRole('region', { name: 'Traseul agentului' })).toHaveTextContent('Se gândește…');

  // The call names Avon: it lights up while the tool runs.
  const running = step('a', { status: 'running', args: { brand: 'avon' } });
  update({ trace: { id: 'a', live: true, steps: [running] } });
  wait(600);
  expect(onStage()).toEqual(['brand:avon']);
  expect(doc.documentElement.getAttribute('data-agent')).toBe('scan');

  const done = step('a', { args: { brand: 'avon' }, graph_focus: { label: 'Audit · Avon', nodes: ['brand:avon', 'talent:inna'], primary: ['brand:avon'], conflicts: [{ s: 'talent:inna', o: 'brand:avon', pred: 'CONFLICT' }] } });
  const second = step('b', { graph_focus: { label: 'Lidl', nodes: ['brand:lidl'], primary: [], conflicts: [] } });
  update({ trace: { id: 'a', live: false, steps: [done, second] } });
  wait(1000);
  expect(onStage().sort()).toEqual(['brand:avon', 'talent:inna']);
  expect(doc.querySelector('.edge').classList.contains('conflict')).toBe(true);
  wait(3000);
  expect(onStage()).toEqual(['brand:lidl']);
  expect(doc.querySelector('.node').__data__.vis).toBe(true); // framing leaves the page's own state alone

  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  await user.click(screen.getByRole('button', { name: /Audit · Avon/ }));
  wait(1500);
  expect(onStage()).toContain('talent:inna');

  act(() => win.select('brand:lidl', 'Lidl'));
  expect(onStage()).toEqual([]);
  expect(doc.documentElement.hasAttribute('data-agent')).toBe(false);
});

describe('the node in the steps panel', () => {
  const focus = {
    label: 'Audit · Avon',
    nodes: ['brand:avon', 'talent:inna', 'brand:lidl'],
    primary: ['brand:avon'],
    conflicts: [],
    stops: ['brand:avon', 'talent:inna'],
    notes: {
      'brand:avon': { name: 'Avon', type: 'brand', found: ['2 campanii'], insight: 'Are istoric cu WBT' },
      'talent:inna': { name: 'INNA', type: 'talent', found: ['Colaborare: 2025'], insight: 'Cunoaște brandul' },
      'brand:lidl': { name: 'Lidl', type: 'brand', found: ['1 campanie'], insight: null },
    },
  };
  const card = (name) => screen.queryByRole('region', { name: `Ce a găsit agentul la ${name}` });

  it('follows the agent from node to node, then lets the user turn the pages', async () => {
    const { onStage, update } = mount({ trace: { id: 't', live: true, steps: [] } });
    update({ trace: { id: 'a', live: true, steps: [step('a', { graph_focus: focus })] } });
    wait(900);
    expect(card('Avon')).toHaveTextContent('2 campanii');
    expect(card('Avon')).toHaveTextContent('Are istoric cu WBT');
    expect(onStage()).toEqual(['brand:avon']);
    wait(2300);
    expect(card('Avon')).toBeNull();
    expect(card('INNA')).toHaveTextContent('2 din 3');

    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    await user.click(screen.getByRole('button', { name: 'Nodul următor' }));
    expect(card('Lidl')).not.toHaveTextContent('A preluat');
    expect(onStage()).toHaveLength(3); // turning a page completes the step on the graph
    wait(5000);
    expect(card('Lidl')).toBeInTheDocument(); // the tour does not take the page back
    expect(screen.getByRole('region', { name: 'Traseul agentului' })).toContainElement(card('Lidl'));
  });

  it('opens at the first node, without the tour, in a reopened conversation', () => {
    const { onStage } = mount({ trace: { id: 'a', live: false, steps: [step('a', { graph_focus: focus })] } });
    wait(8000);
    expect(card('Avon')).toBeInTheDocument();
    expect(onStage()).toHaveLength(3);
  });
});


describe('the prospect layer', () => {
  it('draws the pipeline beside its graph brands, outside the graph, and opens a prospect in its radar', async () => {
    const onOpenProspect = vi.fn();
    const { doc } = mount({ onOpenProspect });
    expect(doc.querySelectorAll('.pl-n')).toHaveLength(0);
    await userEvent.click(screen.getByRole('button', { name: /Arată prospecții din Talent Scouting/ }));
    expect(await screen.findByText(/2 prospecți din Talent Scouting/)).toHaveTextContent('1 fără branduri din graf');
    const [placed, unplaced] = doc.querySelectorAll('.pl-n');
    await wait(50);
    const [x] = placed.getAttribute('transform').match(/[-\d.]+/g).map(Number);
    expect(Math.abs(x - 100)).toBeLessThan(40); // beside Avon
    expect(unplaced.style.display).toBe('none');
    expect(doc.querySelectorAll('.node')).toHaveLength(3); // never one of the page's nodes
    placed.dispatchEvent(new MouseEvent('click', { bubbles: true })); // the page's document has no window of its own
    expect(onOpenProspect).toHaveBeenCalledWith(expect.objectContaining({ channel_id: 'UCa', platform: 'youtube' }));
    await userEvent.click(screen.getByRole('button', { name: /Ascunde prospecții/ }));
    expect(screen.queryByText(/prospecți din Talent Scouting/)).toBeNull();
  });

  it('points at one prospect from the radar, and says why one is not on the map', async () => {
    const { doc, onStage, update } = mount({ focusProspect: { id: 'prospect:yt:UCa', n: 1 } });
    await screen.findByText(/2 prospecți din Talent Scouting/);
    await wait(2000);
    expect(onStage()).toEqual(['brand:avon']);
    expect(doc.querySelector('.pl-n.pl-focus')).not.toBeNull();
    update({ focusProspect: { id: 'prospect:ig:fara', n: 2 } });
    expect(await screen.findByText(/nu are încă branduri din graf/)).toBeInTheDocument();
  });
});
