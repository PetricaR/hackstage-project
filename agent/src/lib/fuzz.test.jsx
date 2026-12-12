import React from 'react';
import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { createSseParser } from './api.js';
import { applyAgentEvent, createAgentMessage, finalizeInterrupted } from './events.js';
import MarkdownRenderer from './MarkdownRenderer.jsx';

// Deterministic PRNG so failures are reproducible.
function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

const ANSWER = [
  '### Recomandare',
  '',
  'Am găsit **3 apartamente** cu *3 camere*, vezi [anunțul](https://www.imobiliare.ro/oferta/apartament-1) și https://storia.ro/x.',
  '',
  '| Anunț | Preț | m² | Etaj |',
  '| :--- | ---: | ---: | --- |',
  '| Tineretului, vedere parc | 189.000 € | 72 | 4/8 |',
  '| Timpuri Noi | 205.000 € | 81 | Parter |',
  '',
  '1. Primul',
  '   - sub-punct cu `cod`',
  '   - [ ] sarcină',
  '2. Al doilea ~~tăiat~~',
  '',
  '> Citat important',
  '',
  '```json',
  '{"pret": 189000}',
  '```',
  '',
  '---',
  'Final <b>fără html</b> și [link rău](javascript:alert(1)).',
].join('\n');

describe('streaming robustness (property-based)', () => {
  it('renders every streaming prefix of a rich answer without throwing or executing unsafe links', () => {
    const { container, rerender } = render(<MarkdownRenderer text="" />);
    // Every prefix, as the text arrives character by character.
    for (let i = 1; i <= ANSWER.length; i++) {
      rerender(<MarkdownRenderer text={ANSWER.slice(0, i)} />);
    }
    expect(container.querySelector('table')).not.toBeNull();
    expect(container.querySelector('a[href^="javascript:"]')).toBeNull();
    expect(container.querySelector('b')).toBeNull(); // raw HTML is never rendered
  });

  it('parses an SSE stream identically however the network splits it', () => {
    const events = [
      { type: 'start', turn_id: 't' },
      { type: 'thought', delta: 'Caut…', text: 'Caut…' },
      { type: 'tool_call', tool: { id: 'c1', name: 'search', status: 'running', args: { q: 'Tineretului, 3 camere' } } },
      { type: 'tool_result', id: 'c1', name: 'search', status: 'done', listings: [{ id: '1', title: 'Ap. „Parc” 3 cam.' }] },
      { type: 'text_delta', delta: 'Rezultat cu diacritice: ăîșțâ €', text: 'Rezultat cu diacritice: ăîșțâ €' },
      { type: 'done', message: { text: 'Gata\n\nlinie nouă' } },
    ];
    const wire = events.map((e, i) => `data: ${JSON.stringify(e)}${i % 2 ? '\r\n\r\n' : '\n\n'}`).join('');
    const bytes = new TextEncoder().encode(wire);
    const random = rng(42);
    for (let run = 0; run < 300; run++) {
      const got = [];
      const parser = createSseParser((e) => got.push(e));
      const decoder = new TextDecoder();
      let pos = 0;
      while (pos < bytes.length) {
        // Random chunk sizes, including splits inside multi-byte UTF-8 characters.
        const size = 1 + Math.floor(random() * 40);
        parser.push(decoder.decode(bytes.slice(pos, pos + size), { stream: true }));
        pos += size;
      }
      parser.push(decoder.decode());
      parser.flush();
      expect(got).toEqual(events);
    }
  });

  it('keeps reply invariants under random event sequences', () => {
    const random = rng(7);
    const pick = (arr) => arr[Math.floor(random() * arr.length)];
    for (let run = 0; run < 500; run++) {
      let msg = createAgentMessage('a');
      const ids = [];
      const steps = 1 + Math.floor(random() * 25);
      let terminal = false;
      for (let i = 0; i < steps; i++) {
        const kind = pick(['thought', 'tool_call', 'tool_result', 'text_delta', 'text_final', 'done', 'error', 'unknown']);
        let evt;
        if (kind === 'tool_call') {
          const id = `c${i}`;
          ids.push(id);
          evt = { type: 'tool_call', tool: { id, name: pick(['a', 'b']), status: 'running' } };
        } else if (kind === 'tool_result') {
          evt = { type: 'tool_result', id: random() < 0.7 ? pick(ids.length ? ids : ['x']) : undefined, name: pick(['a', 'b']), status: pick(['done', 'error']) };
        } else if (kind === 'text_delta') {
          evt = { type: 'text_delta', delta: 'x' };
        } else if (kind === 'done') {
          evt = { type: 'done', message: random() < 0.5 ? { text: 'final' } : undefined };
        } else if (kind === 'error') {
          evt = { type: 'error', error: 'boom' };
        } else {
          evt = { type: kind, delta: 'y', text: random() < 0.5 ? 'z' : undefined };
        }
        msg = applyAgentEvent(msg, evt);
        if (kind === 'done' || kind === 'error') terminal = true;
        // Invariants after every event.
        expect(msg.id).toBe('a');
        expect(Array.isArray(msg.tool_calls)).toBe(true);
        expect(typeof msg.text).toBe('string');
        if (kind === 'error') {
          expect(msg.streaming).toBe(false);
          expect(msg.tool_calls.some((t) => t.status === 'running')).toBe(false);
        }
      }
      // A stream that ends without done/error is always closed out.
      const closed = finalizeInterrupted(msg, { aborted: random() < 0.5 });
      expect(closed.streaming).toBe(false);
      if (!terminal || msg.streaming) expect(closed.tool_calls.some((t) => t.status === 'running')).toBe(false);
    }
  });
});
