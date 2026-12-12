import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App.jsx';
import { WorkflowProgress } from './components/ChatPanel.jsx';
import { goTo } from './lib/navigation.js';

vi.mock('./lib/navigation.js', () => ({ goTo: vi.fn() }));

const AGENT_INFO = {
  status: 'ok',
  user: { user_id: 'petrica.radan@formare.dev', email: 'petrica.radan@formare.dev' },
  model: { name: 'gemini-2.5-pro' },
  oauth: { connected: true, account_email: 'petrica.radan@formare.dev', login_url: '/oauth/login' },
  links: { web_platform_url: 'https://example.test/platform' },
  tools: [
    {
      name: 'imobiliare_search_listings',
      label: 'Căutare Anunțuri Imobiliare.ro',
      category: 'Imobiliare.ro & Piață',
      desc: 'Caută apartamente pe Imobiliare.ro',
    },
    {
      name: 'imobiliare_write_document',
      label: 'Redactare Document în Google Drive (.docx / Docs)',
      category: 'Google Drive & Documente',
      desc: 'Creează oferte de achiziție .docx',
    },
  ],
  custom_mcp_servers: [],
};

const LISTING = {
  id: '275955779',
  title: 'Apartament 3 camere Tineretului',
  url: 'https://www.imobiliare.ro/oferta/apartament-275955779',
  price_eur: 189000,
  usable_sqm: 72,
  rooms: 3,
  floor: 0,
  location: 'Tineretului, București',
};

function json(data, ok = true, status = 200) {
  return { ok, status, json: async () => data };
}

function sse(events) {
  const enc = new TextEncoder();
  const body = new ReadableStream({
    start(controller) {
      for (const e of events) controller.enqueue(enc.encode(`data: ${JSON.stringify(e)}\n\n`));
      controller.close();
    },
  });
  return { ok: true, status: 200, body, json: async () => ({}) };
}

function mockBackend({ sessions = [], streams = [], info = AGENT_INFO } = {}) {
  const calls = [];
  const queue = [...streams];
  vi.spyOn(global, 'fetch').mockImplementation(async (url, init = {}) => {
    const u = String(url);
    const method = init.method || 'GET';
    calls.push({ url: u, method, body: init.body });
    if (u.includes('/api/agent/info')) return json(info);
    if (u.includes('/api/agent/profile') && method === 'PUT') {
      return json({ status: 'ok', profile: { ...info.search_profile, ...JSON.parse(init.body) }, active_filter_count: 4 });
    }
    if (u.includes('/api/agent/stream')) return sse(queue.shift() || []);
    if (u.includes('/api/agent/sessions/')) {
      const id = decodeURIComponent(u.split('/api/agent/sessions/')[1].split('?')[0]);
      if (method === 'PATCH') return json({ session_id: id, title: JSON.parse(init.body).title });
      if (method === 'DELETE') return json({ status: 'deleted', session_id: id });
      const s = sessions.find((x) => x.session_id === id) || {};
      return json({ session_id: id, title: s.title || 'Conversație nouă', messages: s.messages || [], artifacts: [], listings: [] });
    }
    if (u.includes('/api/agent/sessions')) {
      if (method === 'POST') return json({ session_id: 'sess-new', title: 'Conversație nouă', messages: [] });
      return json({ sessions });
    }
    return json({});
  });
  return calls;
}

describe('Imobiliare AI — Agent UI', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('greets the user, shows the WBT workflow cards and the knowledge graph beside the chat', async () => {
    mockBackend();
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByText('Bună, Petrica')).toBeInTheDocument();
    expect(screen.getByText('Pornește de la un brief')).toBeInTheDocument();
    expect(screen.getByText('Verifică exclusivități')).toBeInTheDocument();

    // Desktop: the graph is the main area; the chat panel on the left can be folded away.
    expect(screen.getByTitle('Graful de cunoștințe WBT').getAttribute('src')).toBe('/graph/kg/?v=3');
    await user.click(screen.getByRole('button', { name: 'Ascunde chat-ul' }));
    expect(screen.getByRole('textbox', { name: 'Mesaj către agent', hidden: true }).closest('[inert]')).not.toBeNull();
    await user.click(screen.getByRole('button', { name: 'Arată chat-ul' }));
    expect(screen.queryByRole('button', { name: 'Arată chat-ul' })).not.toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Mesaj către agent' }).closest('[inert]')).toBeNull();
    expect(screen.getByTitle('Graful de cunoștințe WBT')).toBeInTheDocument();
  });

  it('shows where the campaign is once the workflow has started', async () => {
    const step = (id, title, status = 'todo') => [id, { id, title, status }];
    const workflow = {
      steps: Object.fromEntries([
        step('brief', 'Brief', 'done'),
        step('audit', 'Audit', 'needs_input'),
        step('influence_map', 'Hartă de influență'),
        step('talents', 'Talente'),
        step('strategy', 'Strategie'),
        step('campaign', 'Campanie'),
        step('report', 'Raport'),
      ]),
    };
    const { rerender } = render(<WorkflowProgress workflow={workflow} />);
    const progress = screen.getByRole('region', { name: 'Progresul campaniei' });
    expect(progress).toHaveTextContent('Pasul 2 din 7: Audit');
    expect(within(progress).getByText('Brief: Gata')).toBeInTheDocument();
    expect(within(progress).getByText('Așteaptă răspunsul tău')).toBeInTheDocument();
    rerender(<WorkflowProgress workflow={{ steps: Object.fromEntries([step('brief', 'Brief')]) }} />);
    expect(screen.queryByRole('region', { name: 'Progresul campaniei' })).not.toBeInTheDocument();
  });

  it('streams a turn: creates the session lazily, shows steps, answer and listings', async () => {
    const calls = mockBackend({
      streams: [
        [
          { type: 'start', turn_id: 't1', session_id: 'sess-new' },
          { type: 'thought', delta: 'Caut', text: 'Caut anunțuri' },
          {
            type: 'tool_call',
            tool: { id: 'c1', name: 'imobiliare_search_listings', label: 'Căutare Anunțuri Imobiliare.ro', status: 'running' },
          },
          {
            type: 'tool_result',
            id: 'c1',
            name: 'imobiliare_search_listings',
            status: 'done',
            duration_ms: 2300,
            summary: '1 proprietăți returnate',
            listings: [LISTING],
            artifacts: [],
          },
          { type: 'text_delta', delta: 'Am găsit', text: 'Am găsit' },
          { type: 'text_final', text: 'Am găsit **un apartament** potrivit.' },
          {
            type: 'done',
            session_id: 'sess-new',
            session_title: 'Caută 3 camere Tineretului',
            message: { text: 'Am găsit **un apartament** potrivit.', listings: [LISTING], duration_ms: 4100 },
          },
        ],
      ],
    });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('Bună, Petrica');

    const box = screen.getByRole('textbox', { name: 'Mesaj către agent' });
    await user.type(box, 'Caută 3 camere Tineretului{Enter}');

    expect(await screen.findByText('un apartament')).toBeInTheDocument();
    expect(screen.getByText('Caută 3 camere Tineretului', { selector: 'div' })).toBeInTheDocument();
    expect(screen.getByText('189.000 €')).toBeInTheDocument();
    expect(screen.getByText('Parter')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Raționament și 1 pas/ })).toBeInTheDocument();

    // Only one session is created, lazily, on first send.
    expect(calls.filter((c) => c.method === 'POST' && c.url.includes('/api/agent/sessions'))).toHaveLength(1);
    const streamCall = calls.find((c) => c.url.includes('/api/agent/stream'));
    expect(JSON.parse(streamCall.body)).toMatchObject({ session_id: 'sess-new', message: 'Caută 3 camere Tineretului' });

    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Caută 3 camere Tineretului', level: 1 })).toBeInTheDocument()
    );
  });

  it('shows a recoverable error and retries the same prompt', async () => {
    const calls = mockBackend({
      streams: [
        [{ type: 'error', error: 'Quota depășită' }],
        [{ type: 'done', session_id: 'sess-new', message: { text: 'Al doilea răspuns' } }],
      ],
    });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('Bună, Petrica');

    await user.type(screen.getByRole('textbox', { name: 'Mesaj către agent' }), 'Evaluează{Enter}');
    const alert = await screen.findByRole('alert');
    expect(within(alert).getByText('Quota depășită')).toBeInTheDocument();

    await user.click(within(alert).getByRole('button', { name: /Reîncearcă/ }));
    expect(await screen.findByText('Al doilea răspuns')).toBeInTheDocument();
    expect(screen.queryByText('Quota depășită')).not.toBeInTheDocument();
    expect(screen.getAllByText('Evaluează', { selector: 'div' })).toHaveLength(1);
    expect(calls.filter((c) => c.url.includes('/api/agent/stream'))).toHaveLength(2);
  });

  it('renames a conversation through a dialog instead of window.prompt', async () => {
    const promptSpy = vi.spyOn(window, 'prompt');
    const calls = mockBackend({
      sessions: [{ session_id: 's1', title: 'Analiză Tineretului', updated_at: new Date().toISOString() }],
    });
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await user.click(await screen.findByRole('button', { name: 'Opțiuni pentru „Analiză Tineretului”' }));
    await user.click(screen.getByRole('menuitem', { name: 'Redenumește' }));
    const input = screen.getByRole('textbox', { name: 'Titlu' });
    await user.clear(input);
    await user.type(input, 'Oferte Sector 4');
    await user.click(screen.getByRole('button', { name: 'Salvează' }));

    expect(await screen.findByRole('button', { name: 'Oferte Sector 4' })).toBeInTheDocument();
    expect(calls.some((c) => c.method === 'PATCH')).toBe(true);
    expect(promptSpy).not.toHaveBeenCalled();
  });

  it('hides conversations that never got a reply from the history', async () => {
    const now = new Date().toISOString();
    mockBackend({
      sessions: [
        { session_id: 's-full', title: 'Analiză Tineretului', updated_at: now, message_count: 2 },
        { session_id: 's-empty', title: 'Conversație nouă', updated_at: now, message_count: 0 },
      ],
    });
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    expect(await screen.findByRole('button', { name: 'Analiză Tineretului' })).toBeInTheDocument();
    const history = within(screen.getByRole('dialog', { name: 'Istoricul conversațiilor' }));
    expect(history.getByRole('button', { name: 'Conversație nouă' })).toBeInTheDocument(); // the new-chat action
    expect(screen.queryByRole('button', { name: 'Opțiuni pentru „Conversație nouă”' })).not.toBeInTheDocument();
  });

  it('does not duplicate a turn persisted while the conversation was reopened', async () => {
    const enc = new TextEncoder();
    let streamCtl;
    const persisted = [
      { id: 't1-u', role: 'user', text: 'Întrebare unică' },
      { id: 't1-a', role: 'assistant', text: 'Răspuns salvat' },
    ];
    vi.spyOn(global, 'fetch').mockImplementation(async (url, init = {}) => {
      const u = String(url);
      if (u.includes('/api/agent/info')) return json(AGENT_INFO);
      if (u.includes('/api/agent/stream')) {
        const body = new ReadableStream({
          start(c) {
            streamCtl = c;
            c.enqueue(enc.encode(`data: ${JSON.stringify({ type: 'start', turn_id: 't1' })}\n\n`));
          },
        });
        return { ok: true, status: 200, body, json: async () => ({}) };
      }
      if (u.includes('/api/agent/sessions/s1')) return json({ session_id: 's1', title: 'Unu', messages: persisted, artifacts: [], listings: [] });
      if (u.includes('/api/agent/sessions/s2')) return json({ session_id: 's2', title: 'Doi', messages: [], artifacts: [], listings: [] });
      if (u.includes('/api/agent/sessions')) {
        const now = new Date().toISOString();
        return json({ sessions: [
          { session_id: 's1', title: 'Unu', updated_at: now, message_count: 2 },
          { session_id: 's2', title: 'Doi', updated_at: now, message_count: 2 },
        ] });
      }
      return json({});
    });
    window.localStorage.setItem('imobiliare_studio_session_id', 's2');
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await screen.findByRole('button', { name: 'Unu' });

    await user.click(screen.getByRole('button', { name: 'Unu' }));
    await user.type(screen.getByRole('textbox', { name: 'Mesaj către agent' }), 'Întrebare unică{Enter}');
    await screen.findByRole('button', { name: 'Oprește răspunsul' });
    // Leave and come back while the turn is still open; the server already has it.
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await user.click(screen.getByRole('button', { name: 'Doi' }));
    // While its turn streams, the item is announced as "Agentul lucrează: Unu".
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await user.click(screen.getByRole('button', { name: /Unu$/ }));
    await screen.findByText('Răspuns salvat');
    expect(screen.getAllByText('Întrebare unică', { selector: 'div' })).toHaveLength(1);
    streamCtl.enqueue(enc.encode(`data: ${JSON.stringify({ type: 'done', message: { text: 'Răspuns salvat' } })}\n\n`));
    streamCtl.close();
  });

  it('keeps a new draft when the previous draft session finishes being created', async () => {
    let releaseCreate;
    vi.spyOn(global, 'fetch').mockImplementation(async (url, init = {}) => {
      const u = String(url);
      if (u.includes('/api/agent/info')) return json(AGENT_INFO);
      if (u.includes('/api/agent/sessions') && init.method === 'POST') {
        await new Promise((r) => {
          releaseCreate = r;
        });
        return json({ session_id: 'sess-late', title: 'Conversație nouă', messages: [] });
      }
      if (u.includes('/api/agent/sessions')) return json({ sessions: [] });
      if (u.includes('/api/agent/stream')) {
        // Stays open: the first draft's turn keeps streaming in the background.
        const body = new ReadableStream({
          start(c) {
            c.enqueue(new TextEncoder().encode(`data: ${JSON.stringify({ type: 'start', turn_id: 'x' })}\n\n`));
          },
        });
        return { ok: true, status: 200, body, json: async () => ({}) };
      }
      return json({});
    });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText('Bună, Petrica');
    await user.type(screen.getByRole('textbox', { name: 'Mesaj către agent' }), 'Primul mesaj{Enter}');
    await waitFor(() => expect(releaseCreate).toBeTypeOf('function'));
    await user.keyboard('{Control>}{Shift>}o{/Shift}{/Control}');
    releaseCreate();
    await waitFor(() => expect(screen.getByText('Cu ce te ajut azi?')).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await waitFor(() => expect(screen.getByRole('button', { name: /Agentul lucrează: Primul mesaj/ })).toBeInTheDocument());
    // The new draft stays selected; the first turn continues in the background.
    expect(window.localStorage.getItem('imobiliare_studio_session_id')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Oprește răspunsul' })).not.toBeInTheDocument();
    expect(screen.queryByText('Primul mesaj', { selector: 'div' })).not.toBeInTheDocument();
  });

  it('rejects image types Gemini cannot read and accepts supported ones', async () => {
    mockBackend();
    const user = userEvent.setup({ applyAccept: false });
    const { container } = render(<App />);
    await screen.findByText('Bună, Petrica');
    const input = container.querySelector('input[type=file]');
    await user.upload(input, [
      new File(['<svg/>'], 'plan.svg', { type: 'image/svg+xml' }),
      new File(['x'], 'foto.png', { type: 'image/png' }),
    ]);
    // Shown in the snackbar and announced through the live region.
    expect(await screen.findAllByText(/plan\.svg: tip neacceptat/)).not.toHaveLength(0);
    expect(await screen.findByText('foto.png')).toBeInTheDocument();
  });

  it('does not send while an IME composition is active', async () => {
    const calls = mockBackend();
    render(<App />);
    await screen.findByText('Bună, Petrica');
    const box = screen.getByRole('textbox', { name: 'Mesaj către agent' });
    const user = userEvent.setup();
    await user.type(box, 'ș');
    box.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, isComposing: true }));
    expect(calls.some((c) => c.url.includes('/api/agent/stream'))).toBe(false);
  });
});

describe('Guided setup on the first visit', () => {
  const FIRST_VISIT = {
    ...AGENT_INFO,
    user: { ...AGENT_INFO.user, name: 'Ana Pop' },
    search_profile: { oras: 'București', zone_preferate: [], camere: [], pret_max_eur: null, fara_risc_seismic: true },
    onboarding: { needed: true },
  };

  beforeEach(() => {
    window.localStorage.clear();
  });

  it('walks a new client through five questions, saves the profile and runs a first search', async () => {
    const calls = mockBackend({
      info: FIRST_VISIT,
      streams: [[{ type: 'done', session_id: 'sess-new', message: { text: 'Iată cele mai bune 5 opțiuni' } }]],
    });
    const user = userEvent.setup();
    render(<App />);

    const dialog = await screen.findByRole('dialog', { name: 'Ce te aduce aici?' });
    expect(within(dialog).getByText('Pasul 1 din 5')).toBeInTheDocument();
    await user.click(within(dialog).getByRole('radio', { name: /Investiție/ }));
    await user.click(within(dialog).getByRole('button', { name: 'Continuă' }));

    // Picking a zone brings its neighbours in.
    expect(within(dialog).getByRole('heading', { name: 'Unde vrei să locuiești?' })).toBeInTheDocument();
    expect(within(dialog).queryByRole('button', { name: 'Timpuri Noi' })).not.toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: 'Tineretului' }));
    await user.click(within(dialog).getByRole('button', { name: 'Timpuri Noi' }));
    await user.click(within(dialog).getByRole('button', { name: 'Continuă' }));

    await user.click(within(dialog).getByRole('button', { name: '2 camere' }));
    fireEvent.change(within(dialog).getByRole('slider', { name: 'Buget maxim' }), { target: { value: '120000' } });
    expect(within(dialog).getByText('120.000 €')).toBeInTheDocument();
    await user.click(within(dialog).getByRole('button', { name: 'Continuă' }));

    // The profile's default is already on; the client adds one.
    expect(within(dialog).getByRole('button', { name: 'Fără risc seismic' })).toHaveAttribute('aria-pressed', 'true');
    await user.click(within(dialog).getByRole('button', { name: 'Nu la parter' }));
    await user.click(within(dialog).getByRole('button', { name: 'Continuă' }));

    // Optional: offered as a skip until something is picked.
    expect(within(dialog).getByRole('button', { name: 'Sari peste' })).toBeInTheDocument();
    await user.click(within(dialog).getByRole('radio', { name: 'Credit ipotecar' }));
    await user.click(within(dialog).getByRole('button', { name: 'Continuă' }));

    expect(within(dialog).getByRole('heading', { name: 'Gata, Ana!' })).toBeInTheDocument();
    const search = within(dialog).getByRole('button', { name: 'Arată-mi primele potriviri' });
    await waitFor(() => expect(search).toBeEnabled());

    const puts = calls.filter((c) => c.method === 'PUT');
    expect(puts).toHaveLength(1);
    const saved = JSON.parse(puts[0].body);
    expect(saved).toMatchObject({
      persona: 'investitie',
      zone_preferate: ['Tineretului', 'Timpuri Noi'],
      camere: [2],
      pret_max_eur: 120000,
      exclude_parter: true,
      finantare: 'credit',
    });
    expect(saved.onboarding_completed_at).toBeTruthy();
    expect(saved).not.toHaveProperty('fara_risc_seismic');

    await user.click(search);
    expect(screen.queryByRole('heading', { name: 'Gata, Ana!' })).not.toBeInTheDocument();
    expect(await screen.findByText('Iată cele mai bune 5 opțiuni')).toBeInTheDocument();
    const stream = calls.find((c) => c.url.includes('/api/agent/stream'));
    expect(JSON.parse(stream.body).message).toMatch(/randamentul brut din chirie/);
  });

  it('"Mai târziu" closes it for good and lands in the chat', async () => {
    const calls = mockBackend({ info: FIRST_VISIT });
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole('dialog', { name: 'Ce te aduce aici?' });
    await user.click(screen.getByRole('button', { name: 'Mai târziu' }));

    expect(screen.queryByRole('heading', { name: 'Ce te aduce aici?' })).not.toBeInTheDocument();
    expect(screen.getByText('Bună, Ana')).toBeInTheDocument();
    await waitFor(() => expect(calls.some((c) => c.method === 'PUT')).toBe(true));
    expect(Object.keys(JSON.parse(calls.find((c) => c.method === 'PUT').body))).toEqual(['onboarding_completed_at']);
  });

  it('stays closed for a client who already has a profile', async () => {
    mockBackend({ info: { ...FIRST_VISIT, onboarding: { needed: false } } });
    render(<App />);
    expect(await screen.findByText('Bună, Ana')).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Ce te aduce aici?' })).not.toBeInTheDocument();
  });
});

describe('Public Studio account', () => {
  const PUBLIC_INFO = {
    ...AGENT_INFO,
    user: { user_id: 'ana@gmail.com', email: 'ana@gmail.com', name: 'Ana Pop' },
    oauth: { configured: false, connected: false },
    capabilities: { workspace: false, custom_mcp: false },
    auth: { mode: 'google', public: true },
    account: {
      tier: 'free',
      messages_today: 3,
      daily_limit: 10,
      credits: 1,
      credits_required: true,
      can_buy: true,
      packs: [
        { id: 'c1', credits: 1, price_ron: 10, label: '1 raport', recommended: false },
        { id: 'c5', credits: 5, price_ron: 45, label: '5 rapoarte', recommended: true },
      ],
    },
  };

  beforeEach(() => {
    window.localStorage.clear();
    vi.mocked(goTo).mockClear();
    window.history.replaceState(null, '', '/studio');
  });

  function mockPublic({ info = PUBLIC_INFO, stream = null } = {}) {
    const calls = [];
    vi.spyOn(global, 'fetch').mockImplementation(async (url, init = {}) => {
      const u = String(url);
      const method = init.method || 'GET';
      calls.push({ url: u, method, body: init.body });
      if (u.includes('/api/agent/info')) return typeof info === 'function' ? info() : json(info);
      if (u.includes('/api/agent/credits/checkout')) return json({ url: 'https://checkout.stripe.com/c/pay/cs_1' });
      if (u.includes('/api/agent/stream')) return stream ? stream() : sse([]);
      if (u.includes('/api/agent/sessions')) {
        if (method === 'POST') return json({ session_id: 'sess-new', title: 'Conversație nouă', messages: [] });
        return json({ sessions: [] });
      }
      if (u.includes('/auth/logout')) return { ok: true, status: 204, json: async () => ({}) };
      return json({});
    });
    return calls;
  }

  it('shows the sign-in page to a visitor, with how the last sign-in ended', async () => {
    window.history.replaceState(null, '', '/studio?conectare=anulat');
    mockPublic({ info: () => json({ detail: 'Conectează-te cu Google' }, false, 401) });
    render(<App />);

    expect(await screen.findByRole('heading', { name: /Găsește apartamentul potrivit/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Continuă cu Google' })).toHaveAttribute('href', '/auth/google');
    expect(screen.getByRole('alert')).toHaveTextContent('Ai anulat conectarea cu Google.');
    expect(window.location.search).toBe('');
  });

  it("shows the free plan's messages and credits, and buys credits through Stripe", async () => {
    const calls = mockPublic();
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    const panel = await screen.findByRole('region', { name: 'Contul tău' });
    expect(within(panel).getByText('7 din 10 mesaje rămase azi')).toBeInTheDocument();
    expect(within(panel).getByText('1 credit')).toBeInTheDocument();
    // No Workspace on the public Studio.
    expect(screen.queryByText('Analizează dosarul din Drive')).not.toBeInTheDocument();
    expect(screen.queryByText('Conectează Google')).not.toBeInTheDocument();

    await user.click(within(panel).getByRole('button', { name: /Cumpără credite/ }));
    await user.click(await screen.findByRole('button', { name: /5 credite/ }));
    await waitFor(() => expect(goTo).toHaveBeenCalledWith('https://checkout.stripe.com/c/pay/cs_1'));
    const checkout = calls.find((c) => c.url.includes('/api/agent/credits/checkout'));
    expect(JSON.parse(checkout.body)).toEqual({ pack: 'c5' });
  });

  it('offers no purchase while the shop is off', async () => {
    mockPublic({ info: { ...PUBLIC_INFO, account: { ...PUBLIC_INFO.account, can_buy: false, packs: [] } } });
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    const panel = await screen.findByRole('region', { name: 'Contul tău' });
    expect(within(panel).getByText(/Pachetele de credite vin în curând/)).toBeInTheDocument();
    expect(within(panel).queryByRole('button', { name: /Cumpără credite/ })).not.toBeInTheDocument();
  });

  it("updates the counter after a turn and explains when today's messages are used up", async () => {
    let streams = 0;
    mockPublic({
      stream: () => {
        streams += 1;
        if (streams === 1) {
          return sse([
            {
              type: 'done',
              session_id: 'sess-new',
              message: { text: 'Gata' },
              account: { ...PUBLIC_INFO.account, messages_today: 10, credits: 0 },
            },
          ]);
        }
        return json({ detail: 'Ai folosit cele 10 mesaje gratuite de azi.' }, false, 429);
      },
    });
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    const panel = await screen.findByRole('region', { name: 'Contul tău' });

    const box = screen.getByRole('textbox', { name: 'Mesaj către agent' });
    await user.type(box, 'Caută{Enter}');
    await waitFor(() => expect(within(panel).getByText('Ai folosit mesajele de azi')).toBeInTheDocument());
    expect(within(panel).getByText('0 credite')).toBeInTheDocument();

    await user.type(box, 'Încă una{Enter}');
    expect(await screen.findByText('Ai folosit cele 10 mesaje gratuite de azi.')).toBeInTheDocument();
  });

  it('signs out and starts over', async () => {
    const calls = mockPublic();
    const user = userEvent.setup();
    render(<App />);
    await user.click(screen.getByRole('button', { name: 'Istoricul conversațiilor' }));
    await screen.findByRole('region', { name: 'Contul tău' });
    await user.click(screen.getByRole('button', { name: 'Ieși din cont' }));
    await waitFor(() => expect(goTo).toHaveBeenCalledWith('/studio'));
    expect(calls.some((c) => c.url.includes('/auth/logout') && c.method === 'POST')).toBe(true);
  });
});
