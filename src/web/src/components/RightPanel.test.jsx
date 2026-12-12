import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { applyAgentEvent, createAgentMessage } from '../lib/events.js';
import { AgentTrace } from './AgentTrace.jsx';
import { RightPanel } from './RightPanel.jsx';
import { YoutubeRadar } from './YoutubeRadar.jsx';

vi.mock('../lib/api.js', () => ({
  PROSPECTS_CSV_URL: '/api/prospects/export.csv',
  fetchDossier: vi.fn(async () => ({ kind: 'campaign', id: 'X', title: 'X', chapters: [] })),
  dossierMarkdownUrl: vi.fn(() => '/api/dossier/campaign/X?format=md'),
  fetchRadarMeta: vi.fn(async () => ({
    statuses: ['nou', 'de urmărit', 'contactat', 'în discuții', 'semnat', 'nu încă', 'refuzat'],
    categories: ['Food & drink'], tiers: ['emergent', 'mid', 'mare'], key_configured: true, units_today: 562, units_budget: 8000,
  })),
  searchRadar: vi.fn(),
  fetchRosterAudit: vi.fn(),
  fetchRadarChanges: vi.fn(async () => ({ changes: [] })),
  runRadarWeekly: vi.fn(),
  fetchProspects: vi.fn(async () => ({
    prospects: [{ channel_id: 'UCa', url: 'https://www.youtube.com/channel/UCa', name: 'Gusturi Noi', status: 'contactat', notes: [], history: [],
                  radar: { recommendation: { decision: 'Semnează', reason: 'ok' } } }],
    validation: { precision: 1, decided: 1 },
  })),
  saveProspect: vi.fn(async (cid, body) => ({ channel_id: cid, status: body.status, notes: [] })),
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
    const radarTab = screen.getByRole('tab', { name: /Radar YouTube/ });
    expect(radarTab).toHaveTextContent('rezultate noi de la agent');
    await user.click(radarTab);
    expect(radarTab).toHaveAttribute('aria-selected', 'true');
    expect(radarTab).not.toHaveTextContent('rezultate noi');
    expect(screen.getByTitle('Graful de cunoștințe WBT')).toBe(frame); // the iframe stays
    expect(await screen.findByRole('link', { name: 'Gusturi Noi' })).toBeInTheDocument();
  });
});

describe('YoutubeRadar', () => {
  it('shows the checks, the recommendation and the WBT disclaimer, and saves to the pipeline', async () => {
    const user = userEvent.setup();
    const onNotify = vi.fn();
    render(<YoutubeRadar agentResult={result} onAsk={() => {}} onNotify={onNotify} />);
    const card = (await screen.findByRole('link', { name: 'Gusturi Noi' })).closest('article');
    expect(within(card).getByText('Semnează')).toBeInTheDocument();
    expect(within(card).getAllByText('Marcarea reclamelor (ANPC): 1 din 2 colaborări posibil nemarcată')[0]).toHaveClass('sr-only'); // the dot, read aloud
    expect(screen.getByText('Scoruri calculate de WBT, nu de YouTube.')).toBeInTheDocument();
    await user.click(within(card).getByRole('button', { name: /Urmărește/ }));
    expect(api.saveProspect).toHaveBeenCalledWith('UCa', expect.objectContaining({ status: 'de urmărit', snapshot: expect.objectContaining({ name: 'Gusturi Noi' }) }));
    await waitFor(() => expect(within(card).getByText('În pipeline: de urmărit')).toBeInTheDocument());
    expect(onNotify).toHaveBeenCalled();
  });

  it('puts a question about a channel in the composer', async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    render(<YoutubeRadar agentResult={result} onAsk={onAsk} />);
    await user.click(await screen.findByRole('button', { name: 'Întreabă agentul despre „Gusturi Noi”' }));
    expect(onAsk).toHaveBeenCalledWith(expect.stringContaining('youtube:UCa'));
  });

  it('lists the pipeline by status, with the radar precision', async () => {
    const user = userEvent.setup();
    render(<YoutubeRadar onAsk={() => {}} />);
    await user.click(screen.getByRole('button', { name: 'Pipeline' }));
    const group = await screen.findByRole('region', { name: 'contactat' });
    expect(within(group).getByRole('link', { name: 'Gusturi Noi' })).toBeInTheDocument();
    expect(screen.getByText(/Precizia Radarului: 100%/)).toBeInTheDocument();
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
});
