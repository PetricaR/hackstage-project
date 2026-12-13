const API_BASE = (import.meta.env.VITE_AGENT_API_BASE_URL || '').replace(/\/$/, '');

function withUser(path, userId) {
  return userId ? `${API_BASE}${path}?user_id=${encodeURIComponent(userId)}` : `${API_BASE}${path}`;
}

async function readError(res, fallback) {
  const data = await res.json().catch(() => null);
  const detail = data && (typeof data.detail === 'string' ? data.detail : data.error);
  const err = new Error(detail || `${fallback} (${res.status})`);
  err.status = res.status; // 401: not signed in (public Studio); 429: today's messages are used up
  return err;
}

const REQUEST_TIMEOUT_MS = 20000;

// JSON calls fail fast instead of hanging when a backend dependency stalls
// (e.g. the token store retrying an unreachable Firestore for minutes).
async function request(path, { userId, method = 'GET', body, errorLabel, signal, timeoutMs = REQUEST_TIMEOUT_MS } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const forwardAbort = () => controller.abort();
  signal?.addEventListener('abort', forwardAbort, { once: true });
  try {
    const res = await fetch(withUser(path, userId), {
      method,
      signal: controller.signal,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) throw await readError(res, errorLabel);
    return await res.json();
  } catch (err) {
    if (controller.signal.aborted && !signal?.aborted) {
      throw new Error(`${errorLabel}: serviciul nu a răspuns în ${Math.round(timeoutMs / 1000)} s.`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', forwardAbort);
  }
}

export function fetchAgentInfo(userId) {
  return request('/api/agent/info', { userId, errorLabel: 'Nu am putut încărca configurația agentului' });
}

export function fetchSessions(userId) {
  return request('/api/agent/sessions', { userId, errorLabel: 'Nu am putut încărca istoricul' });
}

export function createNewSession(userId) {
  return request('/api/agent/sessions', {
    userId,
    method: 'POST',
    errorLabel: 'Nu am putut crea conversația',
  });
}

export function fetchSessionDetails(sessionId, userId, signal) {
  return request(`/api/agent/sessions/${encodeURIComponent(sessionId)}`, {
    userId,
    signal,
    errorLabel: 'Nu am putut deschide conversația',
  });
}

export function renameSessionApi(sessionId, title, userId) {
  return request(`/api/agent/sessions/${encodeURIComponent(sessionId)}`, {
    userId,
    method: 'PATCH',
    body: { title },
    errorLabel: 'Nu am putut redenumi conversația',
  });
}

export function deleteSessionApi(sessionId, userId) {
  return request(`/api/agent/sessions/${encodeURIComponent(sessionId)}`, {
    userId,
    method: 'DELETE',
    errorLabel: 'Nu am putut șterge conversația',
  });
}

export function addCustomMcpServer(spec, userId) {
  return request('/api/agent/mcp', {
    userId,
    method: 'POST',
    body: { spec },
    errorLabel: 'Nu am putut adăuga serverul MCP',
  });
}

export function removeCustomMcpServer(name, userId) {
  return request(`/api/agent/mcp/${encodeURIComponent(name)}`, {
    userId,
    method: 'DELETE',
    errorLabel: 'Nu am putut elimina serverul MCP',
  });
}

export function fetchUserProfile(userId) {
  return request('/api/agent/profile', {
    userId,
    errorLabel: 'Nu am putut încărca profilul de căutare',
  });
}

export function updateUserProfile(profilePatch, userId) {
  return request('/api/agent/profile', {
    userId,
    method: 'PUT',
    body: profilePatch,
    errorLabel: 'Nu am putut salva profilul de căutare',
  });
}

export function resetUserProfile(userId) {
  return request('/api/agent/profile/reset', {
    userId,
    method: 'POST',
    errorLabel: 'Nu am putut reseta profilul de căutare',
  });
}

// Public Studio: the account's session (Google sign-in) and its credits.
export const SIGN_IN_URL = `${API_BASE}/auth/google`;

export async function signOut() {
  const res = await fetch(`${API_BASE}/auth/logout`, { method: 'POST' });
  if (!res.ok) throw await readError(res, 'Nu am putut închide sesiunea');
}

export function startCreditsCheckout(pack) {
  return request('/api/agent/credits/checkout', {
    method: 'POST',
    body: { pack },
    timeoutMs: 30000,
    errorLabel: 'Nu am putut porni plata',
  });
}

// Vertex AI Memory Bank: what the agent remembers about the user.
export function fetchMemories(userId) {
  return request('/api/agent/memories', { userId, errorLabel: 'Nu am putut încărca Memory Bank' });
}

export function addMemory(text, userId) {
  return request('/api/agent/memories', {
    userId,
    method: 'POST',
    body: { text },
    // Waits for the bank to consolidate the fact with what it already holds.
    timeoutMs: 60000,
    errorLabel: 'Nu am putut salva în Memory Bank',
  });
}

export function deleteMemory(memoryId, userId) {
  return request(`/api/agent/memories/${encodeURIComponent(memoryId)}`, {
    userId,
    method: 'DELETE',
    errorLabel: 'Nu am putut șterge memoria',
  });
}

export function clearMemories(userId) {
  return request('/api/agent/memories', {
    userId,
    method: 'DELETE',
    timeoutMs: 60000,
    errorLabel: 'Nu am putut goli Memory Bank',
  });
}

/**
 * Incremental Server-Sent Events parser. Feed it decoded text chunks; it calls
 * `onEvent` with each parsed JSON `data:` payload. Handles CRLF line endings,
 * `data:` with or without a space, multi-line data fields and events split
 * across network chunks.
 */
export function createSseParser(onEvent) {
  let buffer = '';

  const dispatch = (rawEvent) => {
    const dataLines = [];
    for (const line of rawEvent.split('\n')) {
      if (!line.startsWith('data:')) continue;
      dataLines.push(line.slice(line.startsWith('data: ') ? 6 : 5));
    }
    const payload = dataLines.join('\n').trim();
    if (!payload) return;
    let evt;
    try {
      evt = JSON.parse(payload);
    } catch {
      return; // malformed event; the server only emits JSON payloads
    }
    onEvent(evt);
  };

  return {
    push(text) {
      buffer += text.replace(/\r\n?/g, '\n');
      let sep = buffer.indexOf('\n\n');
      while (sep !== -1) {
        dispatch(buffer.slice(0, sep));
        buffer = buffer.slice(sep + 2);
        sep = buffer.indexOf('\n\n');
      }
    },
    flush() {
      if (buffer.trim()) dispatch(buffer);
      buffer = '';
    },
  };
}

/**
 * Streams an agent turn via Server-Sent Events over POST `/api/agent/stream`.
 * Resolves when the stream ends; rejects on HTTP or network errors (including
 * an AbortError when `signal` is aborted).
 */
export async function streamAgentTurn({ sessionId, userId, message, attachments, graphSelection, signal, onEvent }) {
  const res = await fetch(`${API_BASE}/api/agent/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({
      session_id: sessionId,
      user_id: userId,
      message,
      attachments,
      ...(graphSelection ? { graph_selection: graphSelection } : {}),
    }),
    signal,
  });

  if (!res.ok) throw await readError(res, 'Agentul nu a putut porni');
  if (!res.body) throw new Error('Răspunsul agentului nu poate fi citit în acest browser.');

  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  const parser = createSseParser(onEvent);

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    parser.push(decoder.decode(value, { stream: true }));
  }
  parser.push(decoder.decode());
  parser.flush();
}

// ── Radars (scouting): `platform` is 'youtube' or 'instagram' ───────────────────────────────────────────────
// A fresh search reads dozens of channels: allow minutes, not the default 20 s.
const RADAR_TIMEOUT_MS = 240000;

export function fetchRadarMeta(platform) {
  return request(`/api/radar/meta?${queryString({ platform })}`, { errorLabel: 'Nu am putut încărca Talent Scouting' });
}

const queryString = (params) => new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''));

/** A long job with live progress: `onProgress({ stage, done, total })`, then resolves with the result. Aborting `signal` stops it on the server too. */
async function streamJob(path, { signal, onProgress, errorLabel, cut }) {
  const res = await fetch(`${API_BASE}${path}`, { signal, headers: { Accept: 'text/event-stream' } });
  if (!res.ok || !res.body) throw await readError(res, errorLabel);
  let result = null;
  let error = '';
  const parser = createSseParser((evt) => {
    if (evt.type === 'progress') onProgress?.(evt);
    else if (evt.type === 'result') result = evt.result;
    else if (evt.type === 'error') error = evt.message;
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    parser.push(decoder.decode(value, { stream: true }));
  }
  parser.flush();
  if (error) throw new Error(error);
  if (!result) throw new Error(cut);
  return result;
}

export function searchRadar(params, { platform = 'youtube', ...opts } = {}) {
  return streamJob(`/api/radar/${platform}/stream?${queryString(params)}`, {
    ...opts, errorLabel: `Căutarea pe ${platform === 'instagram' ? 'Instagram' : 'YouTube'} a eșuat`, cut: 'Căutarea s-a întrerupt înainte de rezultat. Încearcă din nou.',
  });
}

/** The saved content analysis of a channel: { analysis: null | {...} }. */
export function fetchContentAnalysis(channel) {
  return request(`/api/radar/content?${queryString({ channel })}`, { errorLabel: 'Nu am putut citi analiza conținutului' });
}

/** Gemini watches the channel's videos: one or two minutes. */
/** `videos`: the ids picked by the user; without them the server picks a sample. */
export function streamContentAnalysis(channel, { videos, ...opts } = {}) {
  return streamJob(`/api/radar/content/stream?${queryString({ channel, videos: videos?.join(',') })}`, {
    ...opts, errorLabel: 'Analiza conținutului a eșuat', cut: 'Analiza s-a întrerupt înainte de rezultat. Încearcă din nou: videoclipurile deja urmărite sunt păstrate.',
  });
}

export function createContentPresentation({ channel, audience, brand }) {
  return request('/api/radar/content/presentation', { method: 'POST', body: { channel, audience, brand: brand || null }, errorLabel: 'Nu am putut crea prezentarea', timeoutMs: RADAR_TIMEOUT_MS });
}

/** One channel in depth. `ref` is a link, an @handle or a channel id. */
export function fetchRadarChannel(ref, { mode, category, brand, platform, signal } = {}) {
  return request(`/api/radar/channel?${queryString({ ref, mode, category, brand, platform })}`, { errorLabel: platform === 'instagram' ? 'Nu am putut citi contul' : 'Nu am putut citi canalul', signal, timeoutMs: RADAR_TIMEOUT_MS });
}

export function fetchRosterAudit({ platform, signal } = {}) {
  return request(`/api/radar/roster-audit?${queryString({ platform })}`, { errorLabel: 'Auditul rosterului a eșuat', signal, timeoutMs: RADAR_TIMEOUT_MS });
}

export function fetchRadarChanges(platform) {
  return request(`/api/radar/changes?${queryString({ platform })}`, { errorLabel: 'Nu am putut încărca schimbările' });
}

export function runRadarWeekly(platform) {
  return request(`/api/radar/weekly?${queryString({ platform })}`, { method: 'POST', errorLabel: 'Rescanarea a eșuat', timeoutMs: RADAR_TIMEOUT_MS });
}

export function fetchProspects(platform) {
  return request(`/api/prospects?${queryString({ platform })}`, { errorLabel: 'Nu am putut încărca pipeline-ul' });
}

export function saveProspect(channelId, body, platform) {
  return request(`/api/prospects/${encodeURIComponent(channelId)}?${queryString({ platform })}`, { method: 'PUT', body, errorLabel: 'Nu am putut salva prospectul' });
}

/** The pipeline of both radars, as a layer over the graph: { nodes, edges, unplaced }. Never part of the graph itself. */
export function fetchProspectLayer({ signal } = {}) {
  return request('/api/graph/prospects', { errorLabel: 'Nu am putut încărca prospecții pe graf', signal });
}

/** Would a creator clash with a graph brand: `brandTies` are the graph brands seen in their posts ({ brand_id, year, videos }). */
export function checkCreatorConflict({ brand, brandTies, talentId, signal }) {
  return request('/api/radar/conflict', {
    method: 'POST', body: { brand, brand_ties: brandTies || [], talent_id: talentId || null }, errorLabel: 'Verificarea conflictului a eșuat', signal,
  });
}

/** The same check against every graph brand at once, grouped by the brand that causes the clash. */
export function checkAllConflicts({ brandTies, talentId, signal }) {
  return request('/api/radar/conflicts', {
    method: 'POST', body: { brand_ties: brandTies || [], talent_id: talentId || null }, errorLabel: 'Verificarea conflictelor a eșuat', signal,
  });
}

export const PROSPECTS_CSV_URL = `${API_BASE}/api/prospects/export.csv`;

// A campaign's or a brand's dossier (kind: 'campaign' | 'brand').
export function fetchDossier(kind, id, { signal } = {}) {
  return request(`/api/dossier/${encodeURIComponent(kind)}/${encodeURIComponent(id)}`, { signal, errorLabel: 'Nu am putut încărca dosarul' });
}

export function dossierMarkdownUrl(kind, id) {
  return `${API_BASE}/api/dossier/${encodeURIComponent(kind)}/${encodeURIComponent(id)}?format=md`;
}

