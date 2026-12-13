import React from 'react';
import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { applyAgentEvent, createAgentMessage } from '../lib/events.js';
import { AgentTrace } from './AgentTrace.jsx';
import { RightPanel } from './RightPanel.jsx';
import { InstagramRadar } from './InstagramRadar.jsx';
import { YoutubeRadar } from './YoutubeRadar.jsx';
import { PLATFORMS, isChannelRef, sortChannels, toCsv } from './radar/format.js';
import { axisTop } from './radar/parts.jsx';

vi.mock('../lib/api.js', () => ({
  PROSPECTS_CSV_URL: '/api/prospects/export.csv',
  fetchDossier: vi.fn(async () => ({ kind: 'campaign', id: 'X', title: 'X', chapters: [] })),
  dossierMarkdownUrl: vi.fn(() => '/api/dossier/campaign/X?format=md'),
  fetchRadarMeta: vi.fn(async () => ({
    statuses: ['nou', 'de urmărit', 'contactat', 'în discuții', 'semnat', 'nu încă', 'refuzat'],
    categories: ['Food & drink'], tiers: ['emergent', 'mid', 'mare'], key_configured: true, units_today: 562, units_budget: 8000,
  })),
  searchRadar: vi.fn(),
  fetchRadarChannel: vi.fn(),
  fetchContentAnalysis: vi.fn(async () => ({ analysis: null })),
  streamContentAnalysis: vi.fn(),
  createContentPresentation: vi.fn(),
  fetchRosterAudit: vi.fn(),
  fetchRadarChanges: vi.fn(async () => ({ changes: [] })),
  runRadarWeekly: vi.fn(),
  fetchProspects: vi.fn(async () => ({
    prospects: [{ channel_id: 'UCa', url: 'https://www.youtube.com/channel/UCa', name: 'Gusturi Noi', status: 'contactat', notes: [], history: [],
                  radar: { recommendation: { decision: 'Semnează', reason: 'ok' } } }],
    validation: { precision: 1, decided: 1 },
  })),
  saveProspect: vi.fn(async (cid, body) => ({ channel_id: cid, status: body.status, notes: [] })),
  checkCreatorConflict: vi.fn(),
  checkAllConflicts: vi.fn(() => new Promise(() => {})),
  fetchProspectLayer: vi.fn(async () => ({ nodes: [], edges: [], unplaced: 0 })),
}));

const api = await import('../lib/api.js');

const candidate = {
  channel_id: 'UCa', name: 'Gusturi Noi', handle: '@gusturinoi', url: 'https://www.youtube.com/channel/UCa', subs: 12000, tier: 'emergent', format: 'Shorts',
  score: 0.81, confidence: 'ridicată', recommendation: { decision: 'Semnează', reason: 'Trece verificările' },
  growth: { ratio: 2, cadence_per_month: 10 }, performance: { views_per_sub: 0.25, engagement: 0.02 },
  checks: {
    active: { status: 'green', label: 'Activ' }, authenticity: { status: 'green', label: 'Fără semnale' }, safety: { status: 'unknown', label: 'Neverificat' },
    disclosure: { status: 'yellow', label: '1 din 2 colaborări posibil nemarcată', evidence: ['„Rețetă” · Pepsi'] },
    agency: { status: 'unknown', label: 'Fără agenție în date (de verificat)' },
  },
  brands: [{ id: 'brand:pepsi', name: 'Pepsi' }], conflict: [], score_parts: [], contacts: {}, sources: ['În trend pe „rețete”'], missing: [],
  roster: { label: 'Acoperă un gol', competes_with: [] }, read_at: '2026-12-13T10:00:00Z',
};
const result = { mode: 'recruit', candidates: [candidate], n_read: 30, read_at: '2026-12-13T10:00:00Z', disclaimer: 'Scoruri calculate de WBT, nu de YouTube.' };

beforeEach(() => vi.clearAllMocks());

describe('RightPanel', () => {
  it('switches tabs without unmounting the graph, and marks new agent results with a dot', async () => {
    const user = userEvent.setup();
    const view = render(<RightPanel mode="main" trace={null} radar={null} onAsk={() => {}} />);
    const frame = screen.getByTitle('Graful de cunoștințe WBT');
    view.rerender(<RightPanel mode="main" trace={null} radar={{ key: 'm1', data: result }} onAsk={() => {}} />);
    const radarTab = screen.getByRole('tab', { name: /Talent Scouting YouTube/ });
    expect(radarTab).toHaveTextContent('rezultate noi de la agent');
    await user.click(radarTab);
    expect(radarTab).toHaveAttribute('aria-selected', 'true');
    expect(radarTab).not.toHaveTextContent('rezultate noi');
    expect(screen.getByTitle('Graful de cunoștințe WBT')).toBe(frame); // the iframe stays
    expect(await screen.findByRole('button', { name: 'Gusturi Noi' })).toBeInTheDocument();
  });
});

const second = {
  ...candidate, channel_id: 'UCb', name: 'Alt Canal', url: 'https://www.youtube.com/channel/UCb', subs: 50000, format: 'long-form', score: 0.4,
  recommendation: { decision: 'Nu încă', reason: 'De verificat' }, growth: { ratio: 0.5, cadence_per_month: 4 }, contacts: { email: 'a@b.ro' },
};
const two = { ...result, candidates: [candidate, second], excluded: { wbt: 2, tier: 3 } };
const detail = {
  candidate: { ...candidate, score: 0.1, confidence: 'medie' }, units_today: 600, disclaimer: 'Calculat de WBT.', prospect: null,
  detail: {
    description: 'Rețete', formats: [{ short: true, label: 'Shorts', n: 2, views_median: 2000, engagement: 0.02, duration_median_s: 45 }],
    weekdays: [{ day: 'luni', n: 2 }],
    uploads: [
      { id: 'v1', title: 'Ciorbă', published: '2026-12-01T10:00:00Z', views: 1000, likes: 5, comments: 1, duration_s: 45, short: true, collab: false },
      { id: 'v2', title: 'Plăcintă', published: '2026-11-01T10:00:00Z', views: 3000, likes: 9, comments: 2, duration_s: 45, short: true, collab: true },
    ],
    collabs: [{ id: 'v2', title: 'Plăcintă', published: '2026-11-01T10:00:00Z', views: 3000, brands: ['Pepsi'], promo_code: null, affiliate: false, marked: false }],
  },
};
const cardNames = () => screen.getAllByRole('article').map((a) => within(a).getByRole('heading').textContent);

describe('YoutubeRadar', () => {
  beforeEach(() => localStorage.clear());

  it('says what needs a look, shows the disclaimer, and saves the figures to the pipeline', async () => {
    const user = userEvent.setup();
    const onNotify = vi.fn();
    render(<YoutubeRadar agentResult={result} onAsk={() => {}} onNotify={onNotify} />);
    const card = (await screen.findByRole('button', { name: 'Gusturi Noi' })).closest('article');
    expect(within(card).getByText('Semnează')).toBeInTheDocument();
    expect(within(card).getByText('Marcarea reclamelor (ANPC): 1 din 2 colaborări posibil nemarcată')).toBeVisible(); // in words, not only on hover
    expect(within(card).getByText('Agenție: Fără agenție în date (de verificat)')).toBeVisible(); // unknown is said, not left out
    expect(within(card).queryByText(/Activitate/)).toBeNull(); // what passed stays quiet
    expect(screen.getByText('Scoruri calculate de WBT, nu de YouTube.')).toBeInTheDocument();
    await user.selectOptions(within(card).getByRole('combobox'), 'de urmărit');
    expect(api.saveProspect).toHaveBeenCalledWith('UCa', expect.objectContaining({
      status: 'de urmărit', snapshot: expect.objectContaining({ name: 'Gusturi Noi' }), last_read: expect.objectContaining({ subs: 12000, growth: 2 }),
    }), 'youtube');
    await waitFor(() => expect(within(card).getByRole('combobox')).toHaveValue('de urmărit'));
    expect(onNotify).toHaveBeenCalled();
  });

  it('puts a question about a channel in the composer', async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    render(<YoutubeRadar agentResult={result} onAsk={onAsk} />);
    await user.click(await screen.findByRole('button', { name: 'Întreabă agentul despre „Gusturi Noi”' }));
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('youtube:UCa'));
  });

  it('lists what the Gemini prefilter took out, with the reason, and says when it did not run', async () => {
    const removed = [{ channel_id: 'UCtv', name: 'Chefi la cuțite', url: 'u', subs: 900000, why: 'emisiune TV', reason: 'clipuri din show' }];
    const { unmount } = render(<YoutubeRadar agentResult={{ ...two, prefilter: { status: 'ok', checked: 3, unchecked: 0, removed } }} onAsk={() => {}} />);
    expect(await screen.findByText('Scoase de prefiltrarea Gemini: 1')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Chefi la cuțite', hidden: true }).closest('li')).toHaveTextContent('emisiune TV · clipuri din show');
    expect(screen.getByRole('checkbox', { name: /Prefiltrare Gemini/, hidden: true })).toBeChecked();
    unmount();
    render(<YoutubeRadar agentResult={{ ...two, prefilter: { status: 'unavailable', checked: 0, unchecked: 2, removed: [] } }} onAsk={() => {}} />);
    expect(await screen.findByText(/Prefiltrarea Gemini nu a răspuns/)).toBeInTheDocument();
  });

  it('filters, sorts and compares the results', async () => {
    const user = userEvent.setup();
    render(<YoutubeRadar agentResult={two} onAsk={() => {}} />);
    await screen.findByRole('button', { name: 'Alt Canal' });
    expect(cardNames()).toEqual(['Gusturi Noi', 'Alt Canal']);
    await user.selectOptions(screen.getByRole('combobox', { name: 'Sortează după' }), 'subs');
    expect(cardNames()).toEqual(['Alt Canal', 'Gusturi Noi']);
    await user.click(screen.getByRole('button', { name: /Cu email/ }));
    expect(cardNames()).toEqual(['Alt Canal']);
    await user.click(screen.getByRole('button', { name: /Cu email/ }));
    for (const box of screen.getAllByRole('checkbox')) await user.click(box);
    await user.click(within(screen.getByRole('group', { name: 'Comparație' })).getByRole('button', { name: 'Compară' }));
    const row = within(screen.getByRole('region', { name: 'Comparație' })).getByRole('row', { name: /^Abonați/ });
    expect(row).toHaveTextContent('(cel mai mare)');
  });

  it('opens a channel with the score of its search, and goes back to the list', async () => {
    const user = userEvent.setup();
    api.fetchRadarChannel.mockResolvedValue(detail);
    render(<YoutubeRadar agentResult={two} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const collabs = await screen.findByRole('region', { name: 'Colaborări (1)' });
    expect(collabs).toHaveTextContent('Posibil nemarcată');
    expect(screen.getByText(/încredere ridicată/).closest('p')).toHaveTextContent('81/100'); // the card's, not the one computed without the search
    await user.click(screen.getByRole('button', { name: 'Înapoi la rezultate' }));
    expect(screen.queryByRole('region', { name: 'Colaborări (1)' })).toBeNull();
    expect(screen.getAllByRole('article')).toHaveLength(2);
  });

  it('checks a brand conflict from the brands in the posts, and shows a saved channel on the graph', async () => {
    const user = userEvent.setup();
    api.fetchRadarMeta.mockResolvedValueOnce({
      statuses: ['nou', 'de urmărit'], categories: [], tiers: [], key_configured: true,
      brands: [{ id: 'brand:coca-cola', name: 'Coca-Cola', subcategory: 'soft drinks' }, { id: 'brand:pepsi', name: 'Pepsi', subcategory: 'soft drinks' }],
    });
    const withTies = { ...candidate, pipeline: { status: 'de urmărit', notes: 0 },
      checks: { ...candidate.checks, disclosure: { ...candidate.checks.disclosure, brand_years: [{ brand_id: 'brand:pepsi', year: 2026, videos: 1 }] } } };
    api.fetchRadarChannel.mockResolvedValue({ ...detail, candidate: withTies });
    api.checkCreatorConflict.mockResolvedValue({
      status: 'success', verdict: 'conflict', brand_id: 'brand:coca-cola', brand: 'Coca-Cola', subcategory: 'soft drinks', n_competitors: 3,
      rule: 'colaborare cu un competitor din aceeași subcategorie în ultimii 1 ani față de 2026',
      from_posts: { conflicts: [{ brand_id: 'brand:pepsi', brand: 'Pepsi', years: [2026, 2026], videos: 1 }], older: [], same_group: [], brands_read: 1 },
      from_graph: null,
    });
    const onShowOnGraph = vi.fn();
    render(<YoutubeRadar agentResult={{ ...result, candidates: [withTies] }} onAsk={() => {}} onShowOnGraph={onShowOnGraph} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const section = await screen.findByRole('region', { name: 'Conflict cu un brand' });
    expect(api.checkAllConflicts).toHaveBeenCalledWith(expect.objectContaining({ brandTies: [{ brand_id: 'brand:pepsi', year: 2026, videos: 1 }] })); // by itself
    await user.selectOptions(within(section).getByRole('combobox'), 'brand:coca-cola');
    expect(api.checkCreatorConflict).toHaveBeenCalledWith(expect.objectContaining({ brand: 'brand:coca-cola', brandTies: [{ brand_id: 'brand:pepsi', year: 2026, videos: 1 }] }));
    expect(await within(section).findByText('Conflict cu Coca-Cola')).toBeInTheDocument();
    expect(within(section).getByRole('link', { name: 'Plăcintă' })).toBeInTheDocument(); // the post that shows it
    await user.click(screen.getByRole('button', { name: 'Arată pe graf' }));
    expect(api.saveProspect).toHaveBeenCalledWith('UCa', expect.objectContaining({ brand_ties: [{ brand_id: 'brand:pepsi', year: 2026, videos: 1 }] }), 'youtube');
    await waitFor(() => expect(onShowOnGraph).toHaveBeenCalledWith('UCa'));
  });

  it('says "Neverificat" when the graph has a competitor without a year', async () => {
    const user = userEvent.setup();
    api.fetchRadarMeta.mockResolvedValueOnce({
      statuses: ['nou'], categories: [], tiers: [], key_configured: true, brands: [{ id: 'brand:oppo', name: 'OPPO', subcategory: 'smartphones' }],
    });
    api.fetchRadarChannel.mockResolvedValue(detail);
    api.checkAllConflicts.mockResolvedValueOnce({
      status: 'success', verdict: 'unverified', brands_checked: 117, n_conflict: 0, n_unverified: 1, n_warning: 0, conflicts: [], older: [], brands_seen: ['Huawei'], rule: 'regula',
      undated: [{ brand_id: 'brand:huawei', brand: 'Huawei', subcategory: 'smartphones', last_year: null, sources: ['graph'], blocks: [{ id: 'brand:oppo', name: 'OPPO' }] }],
    });
    api.checkCreatorConflict.mockResolvedValueOnce({
      status: 'success', verdict: 'unverified', brand_id: 'brand:oppo', brand: 'OPPO', subcategory: 'smartphones', n_competitors: 4, rule: 'regula',
      from_posts: { conflicts: [], older: [], same_group: [], brands_read: 0 },
      from_graph: { talent: 'Irina Rimes', status: 'unverified', conflicts: [], older_or_same_group: [], undated: [{ brand_id: 'brand:huawei', brand: 'Huawei', years: [null, null] }] },
    });
    render(<YoutubeRadar agentResult={result} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const section = within(await screen.findByRole('region', { name: 'Conflict cu un brand' }));
    expect(await section.findByText(/Neverificat pentru 1 brand/)).toBeInTheDocument();
    await user.click(section.getByRole('button', { name: 'Vezi verificarea pentru OPPO' }));
    expect(await section.findByText(/Neverificat: a lucrat cu un competitor/)).toBeInTheDocument();
    expect(section.getByText(/an necunoscut, de verificat/)).toBeInTheDocument();
  });

  it('checks every graph brand by itself when a channel opens, and opens the check of one of them', async () => {
    const user = userEvent.setup();
    api.fetchRadarMeta.mockResolvedValueOnce({
      statuses: ['nou'], categories: [], tiers: [], key_configured: true, brands: [{ id: 'brand:coca-cola', name: 'Coca-Cola', subcategory: 'soft drinks' }],
    });
    const base = { status: 'success', brands_checked: 117, n_conflict: 0, n_warning: 0, conflicts: [], older: [], brands_seen: [], rule: 'regula' };
    api.fetchRadarChannel.mockResolvedValue(detail);
    api.checkAllConflicts.mockRejectedValueOnce(new Error('Picat')).mockResolvedValueOnce({ ...base, verdict: 'unknown' }).mockResolvedValueOnce({
      ...base, verdict: 'conflict', n_conflict: 1, brands_seen: ['Pepsi'],
      conflicts: [{ brand_id: 'brand:pepsi', brand: 'Pepsi', subcategory: 'soft drinks', last_year: 2026, sources: ['posts'], blocks: [{ id: 'brand:coca-cola', name: 'Coca-Cola' }] }],
    });
    api.checkCreatorConflict.mockReturnValue(new Promise(() => {}));
    render(<YoutubeRadar agentResult={result} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const section = within(await screen.findByRole('region', { name: 'Conflict cu un brand' }));
    expect(await section.findByText(/Picat/)).toBeInTheDocument(); // no click needed
    const run = section.getByRole('button', { name: 'Verifică automat' });
    await user.click(run); // again after an error; nothing seen is not "no conflict"
    expect(await section.findByText(/Nu am cu ce compara/)).toBeInTheDocument();
    await user.click(run);
    expect(await section.findByText('Conflict cu 1 brand din 117 verificate')).toBeInTheDocument();
    await user.click(section.getByRole('button', { name: 'Vezi verificarea pentru Coca-Cola' }));
    expect(api.checkCreatorConflict).toHaveBeenLastCalledWith(expect.objectContaining({ brand: 'brand:coca-cola' }));
    expect(section.getByRole('combobox')).toHaveValue('brand:coca-cola');
  });

  it('analyses the content, then makes a presentation only when asked', async () => {
    const user = userEvent.setup();
    const claim = { title: 'Deschide cu farfuria', text: 'Apare prima.', videos: ['v1'] };
    const reading = { hook: 'Farfuria gata', hook_strength: 'puternic', strengths: [{ at: '0:03', s: 3, text: 'Ritm bun' }], weaknesses: [],
      abcd: { letters: [{ letter: 'A', label: 'Atenție', met: 1, of: 2 }, { letter: 'B', label: 'Branding', met: 0, of: 0 }], criteria: [{ letter: 'A', key: 'people', label: 'Cadre strânse', met: true, s: 7, at: '0:07', evidence: 'Farfuria' }] } };
    const analysis = {
      channel_id: 'UCa', name: 'Gusturi Noi', model: 'gemini-4-neon', analyzed_at: '2026-12-13T10:00:00Z', headline: 'Rețetele simple merg', summary: 'Canal de rețete.',
      pillars: [claim], works: [{ ...claim, sets_apart: false }], limits: [claim], recommendations: [claim], ideas: [{ ...claim, hook: 'Farfuria', format: 'Short' }], brand_fit: [claim], failed: [],
      abcd: [{ letter: 'A', key: 'tight_framing', label: 'Cadre strânse', good: [3, 3], weak: [1, 3], gap: 0.67 }],
      videos: [{ id: 'v1', title: 'Ciorbă #reteta', role: 'weak', role_label: 'Sub obișnuit', views: 100, lift: 0.4, watched_s: 300, duration_s: 600, reading }],
    };
    let call;
    api.fetchRadarChannel.mockResolvedValue(detail);
    api.streamContentAnalysis.mockImplementation((id, opts) => new Promise((resolve) => (call = { id, opts, resolve })));
    api.createContentPresentation.mockResolvedValue({
      warning: 'Creatorul a lucrat cu Pepsi', written_by_model: true, artifacts: [{ title: 'Gusturi Noi (PDF)', url: '/api/exports/x.html', kind: 'pdf' }],
    });
    render(<YoutubeRadar agentResult={two} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const box = within(await screen.findByRole('region', { name: 'Analiza conținutului' }));
    await user.click(box.getByRole('button', { name: 'Analizează conținutul' }));
    act(() => call.opts.onProgress({ stage: 'watch', done: 2, total: 8 }));
    expect(box.getByRole('status')).toHaveTextContent('2 din 8');
    await act(async () => call.resolve(analysis));
    expect(box.getByText('Rețetele simple merg')).toBeInTheDocument();
    expect(box.getByText(/e stilul canalului/)).toBeInTheDocument(); // also seen in weak videos: not an explanation
    expect(box.getByRole('link', { name: '0:03', hidden: true })).toHaveAttribute('href', 'https://www.youtube.com/watch?v=v1&t=3s');
    expect(box.getByRole('row', { name: /Cadre strânse.*diferență mare.*3 din 3.*1 din 3/, hidden: true })).toBeInTheDocument();
    expect(box.getByText(/Atenție 1\/2 · Branding nu se aplică/)).toBeInTheDocument(); // nothing promoted: not a zero
    expect(api.createContentPresentation).not.toHaveBeenCalled();
    await user.click(box.getByRole('radio', { name: 'Brand' }));
    await user.type(box.getByRole('textbox', { name: /Brandul/ }), 'Coca-Cola');
    await user.click(box.getByRole('button', { name: 'Creează prezentarea' }));
    expect(api.createContentPresentation).toHaveBeenCalledWith({ channel: 'UCa', audience: 'brand', brand: 'Coca-Cola' });
    expect(await box.findByRole('link', { name: /Gusturi Noi \(PDF\)/ })).toBeInTheDocument();
    expect(box.getByText(/a lucrat cu Pepsi/)).toBeInTheDocument();
  });

  it('analyses exactly the videos picked from the list', async () => {
    const user = userEvent.setup();
    api.fetchRadarChannel.mockResolvedValue(detail);
    api.streamContentAnalysis.mockReturnValue(new Promise(() => {}));
    render(<YoutubeRadar agentResult={two} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const box = within(await screen.findByRole('region', { name: 'Analiza conținutului' }));
    await user.click(box.getByRole('radio', { name: 'Le aleg eu' }));
    expect(box.getByRole('button', { name: 'Alege un videoclip' })).toBeDisabled();
    await user.click(box.getByRole('checkbox', { name: /Plăcintă/ }));
    expect(box.getByRole('button', { name: 'Analizează 1 videoclip' })).toBeEnabled(); // one is enough
    await user.type(box.getByRole('searchbox'), 'ciorba'); // without diacritics; the one picked is hidden but stays picked
    expect(box.queryByRole('checkbox', { name: /Plăcintă/ })).toBeNull();
    await user.click(box.getByRole('checkbox', { name: /Ciorbă/ }));
    await user.click(box.getByRole('button', { name: 'Analizează 2 videoclipuri' }));
    expect(api.streamContentAnalysis).toHaveBeenCalledWith('UCa', expect.objectContaining({ videos: ['v2', 'v1'] }));
  });

  it('analyses a pasted link instead of searching for it', async () => {
    const user = userEvent.setup();
    api.fetchRadarChannel.mockResolvedValue(detail);
    render(<YoutubeRadar onAsk={() => {}} />);
    await user.type(screen.getByRole('textbox', { name: /link de canal/ }), '@gusturinoi');
    await user.click(screen.getByRole('button', { name: 'Analizează canalul' }));
    expect(await screen.findByRole('heading', { name: 'Gusturi Noi' })).toBeInTheDocument();
    expect(api.fetchRadarChannel).toHaveBeenCalledWith('@gusturinoi', expect.anything());
    expect(api.searchRadar).not.toHaveBeenCalled();
  });

  it('shows progress, can be stopped, and remembers the search', async () => {
    const user = userEvent.setup();
    let call;
    api.searchRadar.mockImplementation((params, opts) => new Promise((resolve, reject) => {
      call = { params, opts, resolve };
      opts.signal.addEventListener('abort', () => reject(new DOMException('x', 'AbortError')));
    }));
    render(<YoutubeRadar onAsk={() => {}} />);
    await user.click(screen.getByRole('button', { name: 'Mâncare' }));
    await user.click(screen.getByRole('button', { name: 'Caută' }));
    expect(call.params).toMatchObject({ category: 'food', mode: 'recruit' });
    act(() => call.opts.onProgress({ stage: 'read', done: 4, total: 40 }));
    expect(screen.getByText(/5 din 40/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Oprește' }));
    await waitFor(() => expect(screen.queryByRole('progressbar', { name: 'Căutare' })).toBeNull());
    expect(screen.queryByRole('alert')).toBeNull(); // stopping is not an error
    await user.click(screen.getByRole('button', { name: 'Caută' }));
    await act(async () => call.resolve(two));
    expect(await screen.findAllByRole('article')).toHaveLength(2);
    expect(JSON.parse(localStorage.getItem('wbt.radar.recent'))).toMatchObject([{ params: { category: 'food' }, n: 2 }]);
  });

  it('lists the pipeline by status, with the radar precision', async () => {
    const user = userEvent.setup();
    render(<YoutubeRadar onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Pipeline 1' }));
    const group = await screen.findByRole('region', { name: 'contactat' });
    expect(within(group).getByRole('button', { name: 'Gusturi Noi' })).toBeInTheDocument();
    expect(screen.getByText(/Precizia Talent Scouting: 100%/)).toBeInTheDocument();
  });
});

const reel = {
  ...candidate, channel_id: 'gusturi.noi', handle: '@gusturi.noi', url: 'https://www.instagram.com/gusturi.noi/', format: 'Reels',
  performance: { basis: 'views', views_per_sub: 0.3, engagement: 0.03, views_median: 4000, interactions_median: 120 },
};
const igResult = { ...result, candidates: [reel], partial: true, partial_reason: 'Limita orară Instagram e aproape atinsă.', disclaimer: 'Scoruri calculate de WBT, nu de Instagram.' };
const igDetail = {
  ...detail, candidate: reel,
  detail: {
    ...detail.detail, formats: [{ short: true, label: 'Reels', n: 2, views_median: 2000, engagement: 0.02, duration_median_s: null }],
    uploads: detail.detail.uploads.map((u) => ({ ...u, duration_s: null, url: `https://www.instagram.com/p/${u.id}/` })),
    collabs: detail.detail.collabs.map((u) => ({ ...u, url: `https://www.instagram.com/p/${u.id}/` })),
  },
};

describe('InstagramRadar', () => {
  beforeEach(() => localStorage.clear());

  it('has its own tab, with its own dot, next to the YouTube one', async () => {
    const user = userEvent.setup();
    const view = render(<RightPanel mode="main" trace={null} radar={null} instagram={null} onAsk={() => {}} />);
    view.rerender(<RightPanel mode="main" trace={null} radar={null} instagram={{ key: 'm1', data: igResult }} onAsk={() => {}} />);
    const tab = screen.getByRole('tab', { name: /Talent Scouting Instagram/ });
    expect(tab).toHaveTextContent('rezultate noi de la agent');
    expect(screen.getByRole('tab', { name: /Talent Scouting YouTube/ })).not.toHaveTextContent('rezultate noi');
    await user.click(tab);
    expect(tab).toHaveAttribute('aria-selected', 'true');
    const panel = screen.getByRole('tabpanel', { name: /Talent Scouting Instagram/ });
    expect(await within(panel).findByRole('button', { name: 'Gusturi Noi' })).toBeInTheDocument();
  });

  it('speaks of accounts and followers, says the list is partial, and saves to the Instagram pipeline', async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    render(<InstagramRadar agentResult={igResult} onAsk={onAsk} />);
    const card = (await screen.findByRole('button', { name: 'Gusturi Noi' })).closest('article');
    expect(screen.getByText(/Listă parțială\. Limita orară Instagram/)).toBeInTheDocument();
    expect(screen.getByText('Scoruri calculate de WBT, nu de Instagram.')).toBeInTheDocument();
    expect(within(card).getAllByText(/urmăritori/i).length).toBeGreaterThan(0);
    expect(within(card).queryByText(/abonați/i)).toBeNull();
    await user.selectOptions(within(card).getByRole('combobox'), 'de urmărit');
    expect(api.saveProspect).toHaveBeenCalledWith('gusturi.noi', expect.objectContaining({
      last_read: expect.objectContaining({ interactions_median: 120 }),
    }), 'instagram');
    await user.click(screen.getByRole('button', { name: 'Întreabă agentul despre „Gusturi Noi”' }));
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('instagram:gusturi.noi'));
  });

  it('opens an account without the content analysis the API cannot feed', async () => {
    const user = userEvent.setup();
    api.fetchRadarChannel.mockResolvedValue(igDetail);
    render(<InstagramRadar agentResult={igResult} onAsk={() => {}} />);
    await user.click(await screen.findByRole('button', { name: 'Gusturi Noi' }));
    const collabs = await screen.findByRole('region', { name: 'Colaborări (1)' });
    expect(within(collabs).getByRole('link', { name: /Plăcintă/ })).toHaveAttribute('href', 'https://www.instagram.com/p/v2/');
    expect(api.fetchRadarChannel).toHaveBeenCalledWith('gusturi.noi', expect.objectContaining({ platform: 'instagram' }));
    expect(screen.queryByRole('region', { name: 'Analiza conținutului' })).toBeNull();
    expect(screen.queryByText('Durată')).toBeNull();
  });

  it('keeps its recent searches apart from YouTube', async () => {
    const user = userEvent.setup();
    api.searchRadar.mockResolvedValue(igResult);
    render(<InstagramRadar onAsk={() => {}} />);
    await user.click(screen.getByRole('button', { name: 'Mâncare' }));
    await user.click(screen.getByRole('button', { name: 'Caută' }));
    expect(await screen.findAllByRole('article')).toHaveLength(1);
    expect(api.searchRadar).toHaveBeenCalledWith(expect.objectContaining({ category: 'food' }), expect.objectContaining({ platform: 'instagram' }));
    expect(localStorage.getItem('wbt.radar.recent')).toBeNull();
    expect(JSON.parse(localStorage.getItem('wbt.radar.recent.instagram'))).toMatchObject([{ params: { category: 'food' }, n: 1 }]);
  });
});

describe('radar rules', () => {
  it('tells an Instagram link from words to search for', () => {
    for (const x of ['https://www.instagram.com/gusturi.noi/', 'instagram.com/a_b?igsh=x', '@a.b']) expect(isChannelRef(x, 'instagram')).toBe(true);
    for (const x of ['rețete de post', '@gătit', 'a@b.ro', 'https://www.youtube.com/@a.b']) expect(isChannelRef(x, 'instagram')).toBe(false);
  });
  it('exports Instagram columns in Instagram words', () => {
    const head = toCsv([reel], PLATFORMS.instagram).split('\r\n')[0];
    expect(head).toContain('cont,link');
    expect(head).toContain('urmăritori');
    expect(head).toContain('interacțiuni tipice');
    expect(head).not.toContain('abonați');
  });
  it('tells a channel link from words to search for', () => {
    for (const x of ['https://www.youtube.com/@a.b', 'youtu.be/abcdefghijk', '@gătit', 'UCaaaaaaaaaaaaaaaaaaaaaa']) expect(isChannelRef(x)).toBe(true);
    for (const x of ['rețete de post', 'youtube', 'a@b.ro', '@ab']) expect(isChannelRef(x)).toBe(false);
  });
  it('puts channels without a figure last, both ways', () => {
    const list = [{ subs: null }, { subs: 1 }, { subs: 2 }];
    expect(sortChannels(list, { key: 'subs', dir: 'desc' }).map((c) => c.subs)).toEqual([2, 1, null]);
    expect(sortChannels(list, { key: 'subs', dir: 'asc' }).map((c) => c.subs)).toEqual([1, 2, null]);
  });
  it('exports names that cannot run as formulas', () => {
    expect(toCsv([{ ...candidate, name: '=HYPERLINK("x")' }])).toContain(`"'=HYPERLINK(""x"")"`);
  });
  it('cuts the axis only for an outlier', () => {
    expect(axisTop([1, 2, 3, 4])).toBe(4);
    expect(axisTop([10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 1000])).toBe(15);
  });
});

describe('AgentTrace results', () => {
  it('links the answer to the graph and to the radar', async () => {
    const user = userEvent.setup();
    const onTalent = vi.fn();
    const onChannel = vi.fn();
    render(
      <AgentTrace steps={[{ id: 's', name: 'match_talents', label: 'Selecție talente', status: 'done', graph_focus: { nodes: ['talent:inna'] } }]} live={false}
        currentId="" talents={[{ id: 'talent:inna', name: 'INNA' }, { id: 'talent:x', name: 'Exclus', excluded: true }]} channels={[candidate]}
        onTalent={onTalent} onChannel={onChannel} onPlay={() => {}} onClose={() => {}} onCollapse={() => {}} />
    );
    const results = screen.getByRole('group', { name: 'Rezultatele răspunsului' });
    expect(within(results).queryByText('Exclus')).toBeNull();
    await user.click(within(results).getByRole('button', { name: /INNA/ }));
    expect(onTalent).toHaveBeenCalledWith('talent:inna');
    await user.click(within(results).getByRole('button', { name: /Gusturi Noi/ }));
    expect(onChannel).toHaveBeenCalledWith('UCa');
    expect(screen.getByText('1 pas')).toBeInTheDocument();
  });
});

it('keeps the radar result of a streamed turn', () => {
  const msg = applyAgentEvent(createAgentMessage('a'), { type: 'youtube_candidates', radar: result });
  expect(msg.youtube_candidates.candidates[0].name).toBe('Gusturi Noi');
  expect(applyAgentEvent(msg, { type: 'talents', talents: [{ id: 'talent:inna' }] }).talents).toHaveLength(1);
  expect(applyAgentEvent(msg, { type: 'instagram_candidates', radar: igResult }).instagram_candidates.candidates[0].channel_id).toBe('gusturi.noi');
});
