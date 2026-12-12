import React from 'react';
import { act, fireEvent, render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { GraphPanel } from './GraphPanel.jsx';

// Stands in for the graph page: `select` does what the page's own select() does.
function fakePage() {
  const doc = document.implementation.createHTMLDocument();
  doc.body.innerHTML = '<main class="app"><aside id="insp"><div class="nm"></div></aside></main>';
  const win = { history: { replaceState: (_s, _t, url) => (win.hash = url.startsWith('#') ? url : '') }, hash: '' };
  win.select = (id, label) => {
    doc.querySelector('.nm').textContent = label;
    win.history.replaceState(null, '', id ? `#${encodeURIComponent(id)}` : '/graph/kg/');
  };
  win.location = {
    get hash() {
      return win.hash;
    },
    set hash(h) {
      win.hash = h;
      win.select(decodeURIComponent(h.slice(1)), 'Ales de agent');
    },
  };
  return { doc, win };
}

it("reports the user's clicks in the graph, but not the agent's selections", () => {
  const { doc, win } = fakePage();
  const onSelect = vi.fn();
  const { rerender } = render(<GraphPanel mode="main" onSelect={onSelect} />);
  const frame = screen.getByTitle('Graful de cunoștințe WBT');
  Object.defineProperty(frame, 'contentDocument', { value: doc });
  Object.defineProperty(frame, 'contentWindow', { value: win });
  fireEvent.load(frame);

  act(() => win.select('talent:inna', 'INNA'));
  expect(onSelect).toHaveBeenLastCalledWith({ id: 'talent:inna', label: 'INNA' });

  rerender(<GraphPanel mode="main" onSelect={onSelect} focus={{ nodes: ['brand:avon'], seq: 1 }} />);
  expect(win.hash).toBe('#brand%3Aavon');
  expect(onSelect).toHaveBeenLastCalledWith(null);

  act(() => win.select('brand:avon', 'Avon'));
  expect(onSelect).toHaveBeenLastCalledWith({ id: 'brand:avon', label: 'Avon' });
  act(() => win.select('', ''));
  expect(onSelect).toHaveBeenLastCalledWith(null);
});
