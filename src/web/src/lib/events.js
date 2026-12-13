/**
 * Pure state transitions for one streamed agent turn. Kept free of React side
 * effects so StrictMode's double-invoked updaters cannot duplicate data.
 */

export function createAgentMessage(id) {
  return {
    id,
    role: 'assistant',
    text: '',
    thoughts: '',
    tool_calls: [],
    listings: [],
    artifacts: [],
    citations: [],
    streaming: true,
  };
}

const listingKey = (l) => l?.id || l?.url || '';

/** Prepends `incoming` items that are not already in `existing` (by key). */
export function mergeUnique(existing, incoming, keyOf) {
  if (!incoming || incoming.length === 0) return existing;
  const seen = new Set(existing.map(keyOf).filter(Boolean));
  const fresh = [];
  for (const item of incoming) {
    const key = keyOf(item);
    if (key && seen.has(key)) continue;
    if (key) seen.add(key);
    fresh.push(item);
  }
  return fresh.length ? [...fresh, ...existing] : existing;
}

export const mergeListings = (existing, incoming) => mergeUnique(existing, incoming, listingKey);
export const mergeArtifacts = (existing, incoming) => mergeUnique(existing, incoming, (a) => a?.url || '');

/** Index of the single tool call a `tool_result` event completes, or -1. */
export function findToolIndex(toolCalls, evt) {
  if (evt.id) {
    const byId = toolCalls.findIndex((tc) => tc.id === evt.id);
    if (byId !== -1) return byId;
  }
  return toolCalls.findIndex((tc) => tc.name === evt.name && tc.status === 'running');
}

export function applyAgentEvent(msg, evt) {
  switch (evt.type) {
    case 'thought':
      return { ...msg, thoughts: evt.text ?? `${msg.thoughts || ''}${evt.delta || ''}` };

    case 'tool_call':
      if (!evt.tool) return msg;
      return { ...msg, tool_calls: [...(msg.tool_calls || []), evt.tool] };

    case 'tool_result': {
      const calls = msg.tool_calls || [];
      const idx = findToolIndex(calls, evt);
      const done = {
        ...(evt.tool || (idx !== -1 ? calls[idx] : { id: evt.id, name: evt.name })),
        status: evt.status || 'done',
        summary: evt.summary,
        duration_ms: evt.duration_ms,
      };
      const tool_calls = idx === -1 ? [...calls, done] : calls.map((tc, i) => (i === idx ? done : tc));
      return {
        ...msg,
        tool_calls,
        listings: [...(msg.listings || []), ...(evt.listings || [])],
        artifacts: [...(msg.artifacts || []), ...(evt.artifacts || [])],
      };
    }

    case 'talents':
      return { ...msg, talents: evt.talents || [] };

    case 'youtube_candidates':
      return { ...msg, youtube_candidates: evt.radar || null };

    case 'instagram_candidates':
      return { ...msg, instagram_candidates: evt.radar || null };

    case 'dossier':
      return { ...msg, dossier: evt.dossier || null };

    case 'text_delta':
      return { ...msg, text: evt.text ?? `${msg.text || ''}${evt.delta || ''}` };

    case 'text_final':
      return { ...msg, text: evt.text || msg.text };

    case 'done': {
      const final = evt.message || {};
      return { ...msg, ...final, id: msg.id, streaming: false };
    }

    case 'error':
      return {
        ...msg,
        error: evt.error || 'Eroare necunoscută',
        streaming: false,
        tool_calls: (msg.tool_calls || []).map((tc) => (tc.status === 'running' ? { ...tc, status: 'error' } : tc)),
      };

    default:
      return msg;
  }
}

/** Closes a turn that ended without a `done` event (abort or dropped connection). */
export function finalizeInterrupted(msg, { aborted }) {
  if (!msg.streaming) return msg;
  return {
    ...msg,
    streaming: false,
    stopped: aborted || undefined,
    error: aborted || msg.error ? msg.error : 'Conexiunea cu agentul s-a întrerupt înainte de finalizarea răspunsului.',
    tool_calls: (msg.tool_calls || []).map((tc) =>
      tc.status === 'running' ? { ...tc, status: aborted ? 'cancelled' : 'error' } : tc
    ),
  };
}
