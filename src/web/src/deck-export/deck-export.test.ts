// Decks built by the backend (wbt_agent/exports.py) lay out, export to PowerPoint and to Google Slides requests.
// Fixtures: regenerate with exports.deck_from_facts(facts.researched_campaign("MMB26-AVON-COLORUP")).
import { describe, expect, it } from 'vitest';
import avon from './__fixtures__/avon.deck.json';
import iqos from './__fixtures__/iqos.deck.json';
import type { DeckSpec } from './deck';
import { layoutSlide, themeOf } from './deckLayout';
import { buildChartSheets, buildSlidesRequests } from './googleSlidesApi';
import { deckToPptxBytes } from './pptx';

const decks = { avon: avon as unknown as DeckSpec, iqos: iqos as unknown as DeckSpec };

describe('WBT decks', () => {
  it('use the WBT theme and lay out every slide', () => {
    for (const deck of Object.values(decks)) {
      expect(themeOf(deck).name).toBe('wbt');
      deck.slides.forEach((_s, i) => expect(layoutSlide(deck, i).elements.length).toBeGreaterThan(0));
    }
  });

  it('build Google Slides requests and a linked chart for the chart slide', () => {
    const reqs = buildSlidesRequests(decks.avon);
    expect(reqs.filter((r) => 'createSlide' in r)).toHaveLength(decks.avon.slides.length);
    expect(buildChartSheets(decks.avon)).toHaveLength(decks.avon.slides.filter((s) => s.layout === 'chart').length);
  });

  it('say "dovezi insuficiente" when the verdict is locked', () => {
    const statement = decks.iqos.slides.find((s) => s.layout === 'statement');
    expect(statement?.kicker).toBe('DOVEZI INSUFICIENTE');
    expect(statement?.title).toMatch(/Dovezi insuficiente/);
  });

  it('export an editable PowerPoint file', async () => {
    const bytes = await deckToPptxBytes(decks.avon);
    expect(bytes.byteLength).toBeGreaterThan(10_000);
    expect(String.fromCharCode(bytes[0], bytes[1])).toBe('PK'); // a zip, as .pptx files are
  });
});
