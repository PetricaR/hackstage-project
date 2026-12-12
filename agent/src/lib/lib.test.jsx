import React from 'react';
import { render } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { createSseParser, fetchAgentInfo } from './api.js';
import { applyAgentEvent, createAgentMessage, finalizeInterrupted, mergeListings } from './events.js';
import {
  daysLabel,
  floorLabel,
  formatArea,
  formatDistance,
  formatEur,
  groupSessionsByDate,
  hostLabel,
  pricePerSqm,
  sellerLabel,
} from './format.js';
import MarkdownRenderer from './MarkdownRenderer.jsx';
import { MarkdownBoundary } from './markdown.jsx';
import { normalizeSymbols } from './symbols.js';

describe('createSseParser', () => {
  it('parses events split across chunks, CRLF endings and a trailing event without a blank line', () => {
    const events = [];
    const parser = createSseParser((e) => events.push(e));
    parser.push('data: {"type":"st');
    parser.push('art"}\r\n\r\ndata:{"type":"text_delta","delta":"Bun"}\n\n');
    parser.push('data: {"type":"done"}');
    parser.flush();
    expect(events.map((e) => e.type)).toEqual(['start', 'text_delta', 'done']);
    expect(events[1].delta).toBe('Bun');
  });

  it('ignores comments and malformed payloads', () => {
    const events = [];
    const parser = createSseParser((e) => events.push(e));
    parser.push(': keep-alive\n\ndata: {oops\n\ndata: {"type":"ok"}\n\n');
    expect(events).toEqual([{ type: 'ok' }]);
  });
});

describe('request timeout', () => {
  it('rejects with a clear error instead of hanging when the backend stalls', async () => {
    vi.useFakeTimers();
    try {
      vi.spyOn(global, 'fetch').mockImplementation(
        (_url, init) =>
          new Promise((_resolve, reject) => {
            init.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
          })
      );
      const pending = fetchAgentInfo();
      const assertion = expect(pending).rejects.toThrow(/nu a răspuns în 20 s/);
      await vi.advanceTimersByTimeAsync(20000);
      await assertion;
    } finally {
      vi.useRealTimers();
    }
  });
});

describe('applyAgentEvent', () => {
  it('completes only the matching running tool call', () => {
    let msg = createAgentMessage('a1');
    msg = applyAgentEvent(msg, { type: 'tool_call', tool: { id: 'c1', name: 'search', status: 'running' } });
    msg = applyAgentEvent(msg, { type: 'tool_call', tool: { id: 'c2', name: 'search', status: 'running' } });
    msg = applyAgentEvent(msg, { type: 'tool_result', name: 'search', status: 'done', summary: 'ok' });
    expect(msg.tool_calls.map((t) => t.status)).toEqual(['done', 'running']);
    msg = applyAgentEvent(msg, { type: 'tool_result', id: 'c2', name: 'search', status: 'error' });
    expect(msg.tool_calls.map((t) => t.status)).toEqual(['done', 'error']);
  });

  it('fails tool calls still running when the turn errors', () => {
    let msg = applyAgentEvent(createAgentMessage('a1'), {
      type: 'tool_call',
      tool: { id: 'c1', name: 'x', status: 'running' },
    });
    msg = applyAgentEvent(msg, { type: 'error', error: '503' });
    expect(msg).toMatchObject({ streaming: false, error: '503' });
    expect(msg.tool_calls[0].status).toBe('error');
  });

  it('keeps the local id on done and marks the turn finished', () => {
    const msg = applyAgentEvent(createAgentMessage('a1'), {
      type: 'done',
      message: { id: 'turn-x-a', text: 'Gata', duration_ms: 1200 },
    });
    expect(msg).toMatchObject({ id: 'a1', text: 'Gata', streaming: false, duration_ms: 1200 });
  });

  it('marks interrupted turns and their running tools', () => {
    let msg = applyAgentEvent(createAgentMessage('a1'), {
      type: 'tool_call',
      tool: { id: 'c1', name: 'x', status: 'running' },
    });
    const stopped = finalizeInterrupted(msg, { aborted: true });
    expect(stopped).toMatchObject({ streaming: false, stopped: true });
    expect(stopped.error).toBeUndefined();
    expect(stopped.tool_calls[0].status).toBe('cancelled');
    const dropped = finalizeInterrupted(msg, { aborted: false });
    expect(dropped.error).toMatch(/întrerupt/);
  });

  it('dedupes listings by id or url', () => {
    const merged = mergeListings([{ id: '1' }], [{ id: '1' }, { id: '2' }, { url: 'u' }, { url: 'u' }]);
    expect(merged).toEqual([{ id: '2' }, { url: 'u' }, { id: '1' }]);
  });
});

describe('format helpers', () => {
  it('labels floors using the engine convention', () => {
    expect(floorLabel(0)).toBe('Parter');
    expect(floorLabel(-1)).toBe('Demisol');
    expect(floorLabel(99)).toBe('Mansardă');
    expect(floorLabel(4, 8)).toBe('Et. 4/8');
    expect(floorLabel(null)).toBeNull();
  });

  it('words days on market, distances and seller types in Romanian', () => {
    expect(daysLabel(1)).toBe('1 zi');
    expect(daysLabel(12)).toBe('12 zile');
    expect(daysLabel(20)).toBe('20 de zile');
    expect(daysLabel(105)).toBe('105 zile');
    expect(daysLabel(180)).toBe('180 de zile');
    expect(daysLabel(null)).toBeNull();
    expect(formatDistance(518)).toBe('518 m');
    expect(formatDistance(1200)).toBe('1,2 km');
    expect(formatDistance(0)).toBeNull();
    expect(sellerLabel('individual')).toBe('Proprietar');
    expect(sellerLabel('agency')).toBe('Agenție');
    expect(sellerLabel(undefined)).toBeNull();
  });

  it('formats prices and guards against bad surfaces', () => {
    expect(formatEur(0)).toBeNull();
    expect(pricePerSqm({ price_eur: 100000, usable_sqm: 0 })).toBeNull();
    expect(pricePerSqm({ price_eur: 150000, usable_sqm: 75 })).toMatch(/^2\.000 €\/m²$/);
  });

  it('formats surfaces in Romanian notation and names known portals', () => {
    expect(formatArea('71.79')).toBe('71,79 m²');
    expect(formatArea(67.0)).toBe('67 m²');
    expect(formatArea('0')).toBeNull();
    expect(hostLabel('https://www.imoradar24.ro/oferta/x')).toBe('ImoRadar24');
  });

  it('groups sessions into date buckets', () => {
    const now = new Date('2026-10-17T12:00:00');
    const groups = groupSessionsByDate(
      [
        { session_id: 'a', updated_at: '2026-10-17T09:00:00' },
        { session_id: 'b', updated_at: '2026-10-16T09:00:00' },
        { session_id: 'c', updated_at: '2026-01-01T09:00:00' },
        { session_id: 'd' },
      ],
      now
    );
    expect(groups.map((g) => [g.label, g.items.map((i) => i.session_id)])).toEqual([
      ['Astăzi', ['a']],
      ['Ieri', ['b']],
      ['Mai vechi', ['c', 'd']],
    ]);
  });
});

describe('normalizeSymbols', () => {
  it.each([
    ['Tineretului $\\rightarrow$ Unirii', 'Tineretului → Unirii'],
    ['$\\leftarrow$ Înapoi', '← Înapoi'],
    ['Preț: 195.000 $\\text{€}$', 'Preț: 195.000 €'],
    ['$\\approx 2.100 \\text{ €/m}^2$ în zonă', '≈ 2.100 €/m² în zonă'],
    ['74 m$^2$ utili', '74 m² utili'],
    ['Discount $5\\%$ ($\\ge 10.000\\,\\text{EUR}$)', 'Discount 5% (≥ 10.000 EUR)'],
    ['$$\\frac{195.000 - 178.500}{195.000} \\times 100$$', '(195.000 - 178.500)/195.000 × 100'],
    ['Orientare 25$^\\circ$', 'Orientare 25°'],
    ['\\(150.000 \\euro\\)', '150.000 €'],
    ['Metrou \\rightarrow Piața Unirii', 'Metrou → Piața Unirii'],
    ['Suprafață 74 m^2', 'Suprafață 74 m²'],
  ])('rewrites %j', (input, expected) => {
    expect(normalizeSymbols(input)).toBe(expected);
  });

  it.each([
    'De la $5 și $10 la 3$ pe lună',
    'Preț \\$150 sau \\$200',
    'Formula $\\int_0^1 x\\,dx$ rămâne',
    'Vezi nota \\[1\\]',
    '`$\\rightarrow$` și `m^2`',
    '```latex\n$\\leftarrow$\n```',
    'Text simplu cu € și → deja corect',
  ])('leaves %j as written', (input) => {
    expect(normalizeSymbols(input)).toBe(input);
  });
});

describe('MarkdownRenderer', () => {
  it('shows LaTeX symbols as Unicode and keeps "~" as approximately', () => {
    const { container } = render(
      <MarkdownRenderer text={'Prețul $\\rightarrow$ ~2.100 €/m² față de ~2.300 €/m² în m$^2$ util.'} />
    );
    expect(container.textContent).toBe('Prețul → ~2.100 €/m² față de ~2.300 €/m² în m² util.');
    expect(container.querySelector('del')).toBeNull();
  });

  it('renders a half-streamed table row without hanging', () => {
    const { container } = render(<MarkdownRenderer text={'Rezultate:\n\n| Preț | 100'} />);
    expect(container.textContent).toContain('Preț');
  });

  it('nests answer headings under the conversation outline without skipping levels', () => {
    const { container } = render(<MarkdownRenderer text={'### Recomandare\n\ntext\n\n#### Detalii'} />);
    expect([...container.querySelectorAll('h3, h4, h5, h6')].map((h) => h.tagName)).toEqual(['H3', 'H4']);
    expect(container.querySelector('h3').className).toBe('md-h3');
  });

  it('shows the canonical offer URL even when the link label is formatted', () => {
    const { container } = render(
      <MarkdownRenderer text={'[**Apartament 3 camere**](https://www.imobiliare.ro/oferta/apartament-9)'} />
    );
    expect(container.querySelector('a').textContent).toContain('https://www.imobiliare.ro/oferta/apartament-9');
  });

  it('falls back to plain text when rendering fails', () => {
    const Boom = () => {
      throw new Error('chunk failed');
    };
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    const { container } = render(
      <MarkdownBoundary text={'**Text** intact'}>
        <Boom />
      </MarkdownBoundary>
    );
    spy.mockRestore();
    expect(container.textContent).toBe('**Text** intact');
  });

  it('labels table cells with their column for the narrow card layout', () => {
    const md = '| Talent | **Scor** |\n| :--- | :---: |\n| Selly | 0.794<br>OK <script>x</script> |';
    const { container } = render(<MarkdownRenderer text={md} />);
    expect(container.querySelector('table').dataset.cols).toBe('2');
    const cell = container.querySelectorAll('td')[1];
    expect(cell.dataset.label).toBe('Scor');
    expect(cell.querySelector('br')).not.toBeNull();
    expect(cell.querySelector('script')).toBeNull();
  });

  it('renders GFM tables, nested lists and safe links', () => {
    const md = [
      '| Zonă | Preț |',
      '| --- | --- |',
      '| Tineretului | 195.000 € |',
      '',
      '- unu',
      '  - doi',
      '',
      '[Anunț](https://www.imobiliare.ro/oferta/apartament-123) și [rău](javascript:alert(1))',
    ].join('\n');
    const { container } = render(<MarkdownRenderer text={md} />);
    expect(container.querySelector('table td')?.textContent).toBe('Tineretului');
    expect(container.querySelector('li ul li')?.textContent).toBe('doi');
    const links = [...container.querySelectorAll('a')];
    expect(links[0].getAttribute('target')).toBe('_blank');
    expect(links[0].textContent).toContain('https://www.imobiliare.ro/oferta/apartament-123');
    expect(links.some((a) => (a.getAttribute('href') || '').startsWith('javascript:'))).toBe(false);
  });
});
