import React, { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { ArrowDown, CloudOff, Coins, Pencil, RotateCcw, Trash2 } from 'lucide-react';
import {
  addCustomMcpServer,
  createNewSession,
  deleteSessionApi,
  fetchAgentInfo,
  fetchSessionDetails,
  fetchSessions,
  removeCustomMcpServer,
  renameSessionApi,
  resetUserProfile,
  signOut,
  startCreditsCheckout,
  streamAgentTurn,
  updateUserProfile,
} from './lib/api.js';
import {
  applyAgentEvent,
  createAgentMessage,
  finalizeInterrupted,
} from './lib/events.js';
import { inertProps, storage, useMediaQuery, useStableCallback, useTheme } from './lib/hooks.js';
import { goTo } from './lib/navigation.js';
import { cssSupports } from './lib/topLayer.js';
import { AppBar } from './components/AppBar.jsx';
import { ChatPanel, clampChatWidth } from './components/ChatPanel.jsx';
import { WelcomeHero } from './components/WelcomeHero.jsx';
import { MessageBubble } from './components/MessageBubble.jsx';
import { Composer, ACCEPTED_FILES } from './components/Composer.jsx';
import { RightPanel } from './components/RightPanel.jsx';
import { Button, Dialog, EmptyState, Snackbar, TooltipLayer } from './components/ui.jsx';
import { SwipeDrawer } from './components/SwipeDrawer.jsx';
import { UserProfileModal } from './components/UserProfileModal.jsx';
import { Onboarding } from './components/Onboarding.jsx';
import { SignIn } from './components/SignIn.jsx';

const STORAGE_SESSION_KEY = 'wbt_studio_session_id';
const DEFAULT_TITLE = 'Conversație nouă';
const supportsInitialTarget = cssSupports('scroll-initial-target', 'nearest');
const STORAGE_CHAT_COLLAPSED = 'wbt_studio_chat_collapsed';
const STORAGE_CHAT_WIDTH = 'wbt_studio_chat_px';

// Files travel base64-encoded (+33%) inline to Gemini, whose request limit is
// 20 MB, so limits are checked on the encoded size with headroom for the text.
const MAX_FILE_BYTES = 14 * 1024 * 1024;
const MAX_TOTAL_ENCODED_BYTES = 19 * 1024 * 1024;
const encodedSize = (bytes) => Math.ceil(bytes / 3) * 4;
// Image types Gemini accepts inline; others (svg, gif, bmp…) would fail mid-turn.
const SUPPORTED_IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/heic', 'image/heif'];
const MAX_FILES = 10;
const MAX_RETAINED_REQUESTS = 5; // failed turns whose attachments are kept for "Reîncearcă"
const ACCEPTED_EXTENSIONS = ACCEPTED_FILES.split(',');
const MIME_BY_EXTENSION = {
  '.md': 'text/markdown',
  '.csv': 'text/csv',
  '.txt': 'text/plain',
  '.json': 'application/json',
  '.pdf': 'application/pdf',
  '.doc': 'application/msword',
  '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.heic': 'image/heic',
};

const extensionOf = (name) => {
  const m = /\.[^.]+$/.exec(String(name || '').toLowerCase());
  return m ? m[0] : '';
};

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || '');
      resolve(res.includes(',') ? res.split(',', 2)[1] : res);
    };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

// One-shot query parameters, dropped once read so a reload does not repeat them:
// `?onboarding=1` reopens the guided setup, `?conectare=` is how a Google
// sign-in ended, `?credite=` how a Stripe checkout did.
function takeParam(name) {
  try {
    const url = new URL(window.location.href);
    const value = url.searchParams.get(name);
    if (value === null) return null;
    url.searchParams.delete(name);
    window.history.replaceState(window.history.state, '', url);
    return value;
  } catch {
    return null;
  }
}

const takeOnboardingParam = () => takeParam('onboarding') === '1';

const CHECKOUT_OUTCOMES = {
  succes: 'Plata a fost primită. Creditele apar în cont în câteva secunde.',
  anulat: 'Plata a fost anulată; nu s-a încasat nimic.',
};

const formatLei = (value) => `${new Intl.NumberFormat('ro-RO', { maximumFractionDigits: 2 }).format(value)} lei`;

function ConversationSkeleton() {
  return (
    <div className="w-full space-y-8 px-4 pt-6" aria-hidden="true">
      <div className="ml-auto h-11 w-2/5 animate-pulse rounded-3xl bg-surface-container-high" />
      <div className="flex gap-4">
        <div className="h-7 w-7 animate-pulse rounded-full bg-surface-container-high" />
        <div className="flex-1 space-y-2.5">
          <div className="h-4 w-11/12 animate-pulse rounded-full bg-surface-container-high" />
          <div className="h-4 w-4/5 animate-pulse rounded-full bg-surface-container-high" />
          <div className="h-4 w-3/5 animate-pulse rounded-full bg-surface-container-high" />
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const isDesktop = useMediaQuery('(min-width: 1024px)');
  const { theme, cycleTheme } = useTheme();

  const [agentInfo, setAgentInfo] = useState(null);
  const [booting, setBooting] = useState(true);
  const [bootError, setBootError] = useState('');
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState('');
  const [sessionTitle, setSessionTitle] = useState('');
  const [messages, setMessages] = useState([]);
  const [loadingSession, setLoadingSession] = useState(false);
  const [composerText, setComposerText] = useState('');
  const [attachments, setAttachments] = useState([]);
  const [readingFiles, setReadingFiles] = useState(0); // attachments still being read
  const [streaming, setStreaming] = useState(null); // { sessionId, agentMsgId } of the in-flight turn

  const [chatCollapsed, setChatCollapsed] = useState(() => storage.get(STORAGE_CHAT_COLLAPSED) === '1');
  const [chatWidth, setChatWidth] = useState(() => {
    const saved = storage.get(STORAGE_CHAT_WIDTH);
    return saved ? clampChatWidth(saved) : null; // null: a share of the window
  });
  const [historyOpen, setHistoryOpen] = useState(false); // past conversations, over the chat
  const [graphSelection, setGraphSelection] = useState(null); // { id, label } clicked by the user in the graph
  const [graphOpen, setGraphOpen] = useState(false); // graph drawer (small screens; always visible on desktop)
  const [workflow, setWorkflow] = useState(null); // the seven steps, from brief to report

  const [snack, setSnack] = useState(null);
  const [dialog, setDialog] = useState(null); // { type: 'rename' | 'delete', session }
  const [renameValue, setRenameValue] = useState('');
  const [dialogBusy, setDialogBusy] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(false);
  const [signedOut, setSignedOut] = useState(null); // null, or how the last sign-in ended ('' when it did not start)
  const [creditsOpen, setCreditsOpen] = useState(false);
  const [checkoutPack, setCheckoutPack] = useState('');
  const [status, setStatus] = useState({ id: 0, message: '' }); // single polite live region
  const [showJump, setShowJump] = useState(false);
  const [snackAnchor, setSnackAnchor] = useState(null);
  const [viewKey, setViewKey] = useState(0); // remounts the scroller per loaded conversation

  const uidRef = useRef(undefined);
  const activeSessionRef = useRef('');
  const streamRef = useRef(null); // { sessionId, user, agent, controller, reset }
  const requestsRef = useRef(new Map()); // agent message id -> { text, files } for retry
  const localTitlesRef = useRef(new Map()); // session id -> title derived from the first prompt
  const deletedIdsRef = useRef(new Set()); // deleted while a list refresh may still be in flight
  const loadSeqRef = useRef(0);
  const initRef = useRef(false);
  const scrollRef = useRef(null);
  const atBottomRef = useRef(true);
  const forceScrollRef = useRef(false);
  const pinUntilRef = useRef(0);
  const composerRef = useRef(null);
  const composerRootRef = useRef(null);
  const drivePollRef = useRef(null);
  const attachmentsRef = useRef([]); // latest attachments, for limit checks across overlapping adds
  const pendingFilesRef = useRef({ count: 0, bytes: 0 }); // files accepted but still being read

  const announce = useCallback((message) => {
    setStatus((prev) => ({ id: prev.id + 1, message }));
  }, []);

  const showSnack = useCallback(
    (message, action) => {
      setSnack({ id: `${Date.now()}-${Math.random()}`, message, action });
      announce(message);
    },
    [announce]
  );

  useEffect(() => {
    if (!snack) return undefined;
    const t = setTimeout(() => setSnack(null), snack.action ? 8000 : 5000);
    return () => clearTimeout(t);
  }, [snack]);

  const focusComposer = () => requestAnimationFrame(() => composerRef.current?.focus({ preventScroll: true }));

  const selectSessionId = (sid) => {
    activeSessionRef.current = sid;
    setActiveSessionId(sid);
    storage.set(STORAGE_SESSION_KEY, sid || null);
  };

  const clearConversation = () => {
    setGraphSelection(null);
    setWorkflow(null);
    setMessages([]);
    setSessionTitle('');
  };

  // A new conversation is a local draft until the first message is sent, so
  // empty sessions never pile up in the history.
  const startDraft = useStableCallback(() => {
    loadSeqRef.current += 1;
    setLoadingSession(false);
    selectSessionId('');
    clearConversation();
    setViewKey((k) => k + 1);
    focusComposer();
  });

  const loadSession = useStableCallback(async (sid) => {
    if (!sid) return;
    const seq = ++loadSeqRef.current;
    // A turn for this session that is in flight now may finish (and clear
    // streamRef) before the GET resolves, so keep a handle to it.
    const liveAtStart = streamRef.current?.sessionId === sid ? streamRef.current : null;
    selectSessionId(sid);
    clearConversation();
    setSessionTitle(sessions.find((s) => s.session_id === sid)?.title || '');
    setLoadingSession(true);
    try {
      const data = await fetchSessionDetails(sid, uidRef.current);
      if (seq !== loadSeqRef.current) return; // a newer selection won
      let msgs = data.messages || [];
      const live = (streamRef.current?.sessionId === sid ? streamRef.current : null) || liveAtStart;
      // The server persists a turn (ids `${turn_id}-u/-a`) just before `done`;
      // append the live copy only if this response does not already hold it.
      if (live && !(live.turnId && msgs.some((m) => m.id === `${live.turnId}-a`))) {
        msgs = [...msgs, live.user, live.agent];
      }
      forceScrollRef.current = 'load';
      setViewKey((k) => k + 1);
      setMessages(msgs);
      setSessionTitle(withLocalTitle(data).title || '');
      setWorkflow(data.workflow || null);
    } catch (err) {
      if (seq !== loadSeqRef.current) return;
      showSnack(err.message || 'Nu am putut deschide conversația.', {
        label: 'Reîncearcă',
        onClick: () => loadSession(sid),
      });
    } finally {
      if (seq === loadSeqRef.current) setLoadingSession(false);
    }
  });

  // The server titles a session only after its first turn completes; until
  // then keep the title we derived from the prompt so the UI stays consistent.
  const withLocalTitle = (sess) => {
    const local = localTitlesRef.current.get(sess.session_id);
    if (!local) return sess;
    if (sess.title && sess.title !== DEFAULT_TITLE) {
      localTitlesRef.current.delete(sess.session_id);
      return sess;
    }
    return { ...sess, title: local };
  };

  const refreshSessions = useStableCallback(async () => {
    try {
      const resp = await fetchSessions(uidRef.current);
      setSessions((resp.sessions || []).filter((s) => !deletedIdsRef.current.has(s.session_id)).map(withLocalTitle));
    } catch {
      // keep the current list; the next successful refresh reconciles it
    }
  });

  const refreshAgentInfo = useStableCallback(async ({ announceDrive = false } = {}) => {
    try {
      const wasConnected = Boolean(agentInfo?.oauth?.connected);
      const info = await fetchAgentInfo(uidRef.current);
      setAgentInfo(info);
      if (announceDrive && info?.oauth?.connected && !wasConnected) showSnack('Google Drive este conectat.');
    } catch {
      // non-critical refresh
    }
  });

  const init = useStableCallback(async () => {
    setBooting(true);
    setBootError('');
    try {
      const info = await fetchAgentInfo();
      setAgentInfo(info);
      uidRef.current = info?.user?.user_id;
      if (info?.onboarding?.needed || takeOnboardingParam()) setOnboardingOpen(true);
      const resp = await fetchSessions(uidRef.current);
      const list = resp.sessions || [];
      setSessions(list);
      const stored = storage.get(STORAGE_SESSION_KEY);
      if (stored && list.some((s) => s.session_id === stored)) {
        setBooting(false);
        await loadSession(stored);
      } else {
        startDraft();
      }
      const checkout = takeParam('credite');
      if (CHECKOUT_OUTCOMES[checkout]) showSnack(CHECKOUT_OUTCOMES[checkout]);
    } catch (err) {
      if (err?.status === 401) setSignedOut(takeParam('conectare') || '');
      else setBootError(err.message || 'Serviciul agentului nu răspunde.');
    } finally {
      setBooting(false);
    }
  });

  useEffect(() => {
    if (initRef.current) return; // StrictMode runs mount effects twice in development
    initRef.current = true;
    init();
  }, [init]);

  useEffect(() => {
    const onMessage = (e) => {
      if (e?.data?.type === 'imobiliare-oauth-complete') {
        clearInterval(drivePollRef.current);
        drivePollRef.current = null;
        refreshAgentInfo({ announceDrive: true });
      }
    };
    window.addEventListener('message', onMessage);
    return () => {
      window.removeEventListener('message', onMessage);
      clearInterval(drivePollRef.current);
    };
  }, [refreshAgentInfo]);

  useEffect(() => {
    document.title = sessionTitle ? `${sessionTitle} · Imobiliare AI` : 'Imobiliare AI';
  }, [sessionTitle]);

  useEffect(() => {
    if (isDesktop) setGraphOpen(false);
  }, [isDesktop]);

  useEffect(() => {
    storage.set(STORAGE_CHAT_COLLAPSED, chatCollapsed ? '1' : null);
  }, [chatCollapsed]);

  useEffect(() => {
    storage.set(STORAGE_CHAT_WIDTH, chatWidth);
  }, [chatWidth]);

  const toggleChat = () => {
    setHistoryOpen(false);
    setChatCollapsed((c) => !c);
  };

  // Keyboard shortcut used by Google's AI apps for a new chat.
  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 'o') {
        e.preventDefault();
        setHistoryOpen(false);
        setChatCollapsed(false);
        startDraft();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [startDraft]);

  // Follow the stream only while the reader is at the bottom.
  useLayoutEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    if (messages.length === 0) {
      el.scrollTop = 0; // welcome screen reads top-down
      atBottomRef.current = true;
      return;
    }
    if (forceScrollRef.current || atBottomRef.current) {
      if (forceScrollRef.current) pinUntilRef.current = Date.now() + 2500;
      // A freshly loaded conversation mounts a new scroller whose bottom
      // sentinel uses `scroll-initial-target`; script only as the fallback.
      if (!(forceScrollRef.current === 'load' && supportsInitialTarget)) el.scrollTop = el.scrollHeight;
      forceScrollRef.current = false;
      atBottomRef.current = true;
      setShowJump(false);
    }
  }, [messages, loadingSession]);

  // Content can grow after the scroll above (lazy Markdown chunk, images,
  // streamed cards): stay pinned while streaming or just after a load.
  const hasMessages = messages.length > 0;
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !hasMessages || typeof ResizeObserver === 'undefined') return undefined;
    const ro = new ResizeObserver(() => {
      const pinning = streamRef.current || Date.now() < pinUntilRef.current;
      if (atBottomRef.current && pinning) el.scrollTop = el.scrollHeight;
    });
    if (el.firstElementChild) ro.observe(el.firstElementChild);
    return () => ro.disconnect();
  }, [hasMessages, loadingSession, booting, viewKey]);

  // Keep the snackbar just above the composer, whatever its current height.
  useEffect(() => {
    const el = composerRootRef.current;
    if (!el) return undefined;
    const measure = () => {
      const r = el.getBoundingClientRect();
      setSnackAnchor({ left: r.left, width: r.width, bottom: window.innerHeight - r.top + 8 });
    };
    measure();
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(measure) : null;
    ro?.observe(el);
    window.addEventListener('resize', measure);
    return () => {
      ro?.disconnect();
      window.removeEventListener('resize', measure);
    };
  }, []);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const nearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 96;
    atBottomRef.current = nearBottom;
    setShowJump((prev) => (prev === !nearBottom ? prev : !nearBottom));
  };

  const jumpToLatest = () => {
    const el = scrollRef.current;
    if (!el) return;
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    el.scrollTo({ top: el.scrollHeight, behavior: reduce ? 'auto' : 'smooth' });
  };

  // ---------------------------------------------------------------------
  // Streaming
  // ---------------------------------------------------------------------

  const pushLive = (live) => {
    const agent = live.agent;
    setMessages((prev) => prev.map((m) => (m.id === agent.id ? agent : m)));
  };

  const handleStreamEvent = (live, evt) => {
    if (streamRef.current !== live) return;
    if (evt.type === 'profile_updated' && evt.profile) {
      setAgentInfo((prev) =>
        prev
          ? {
              ...prev,
              search_profile: evt.profile,
              active_filter_count: evt.active_filter_count ?? prev.active_filter_count ?? 0,
            }
          : prev
      );
      showSnack('Agentul a memorat noile preferințe în profilul tău.', {
        label: 'Vezi profilul',
        onClick: () => setProfileOpen(true),
      });
      return;
    }
    if (evt.type === 'done' && evt.reset) {
      live.reset = true;
      live.agent = { ...live.agent, streaming: false };
      pushLive(live);
      return;
    }
    if (evt.type === 'start' && evt.turn_id) live.turnId = evt.turn_id;
    live.agent = applyAgentEvent(live.agent, evt);
    pushLive(live);

    const visible = activeSessionRef.current === live.sessionId;
    if ((evt.type === 'workflow_state' || evt.type === 'done') && visible && evt.workflow) setWorkflow(evt.workflow);
    if (evt.type === 'done') {
      if (evt.account) setAgentInfo((prev) => (prev ? { ...prev, account: evt.account } : prev));
      const title = evt.session_title;
      if (title) {
        setSessions((prev) => prev.map((s) => (s.session_id === live.sessionId ? { ...s, title } : s)));
        if (visible) setSessionTitle(title);
      }
      announce('Răspunsul agentului este gata.');
    }
    if (evt.type === 'error') announce('Agentul a întâmpinat o eroare.');
  };

  const sendPrompt = useStableCallback(async (overrideText, { files: overrideFiles, selection: overrideSelection } = {}) => {
    const fromComposer = overrideText === undefined;
    const text = String(fromComposer ? composerText : overrideText).trim();
    const files = fromComposer ? attachments : overrideFiles || [];
    const selection = (fromComposer ? graphSelection : overrideSelection) || null;
    if (!text && files.length === 0) return;
    if (streamRef.current) {
      showSnack('Agentul încă lucrează la răspunsul anterior.');
      return;
    }
    if (fromComposer && readingFiles > 0) {
      showSnack('Așteaptă să se termine citirea fișierelor atașate.');
      return;
    }
    if (fromComposer) {
      setComposerText('');
      attachmentsRef.current = [];
      setAttachments([]);
    }

    const stamp = Date.now();
    const userMsg = {
      id: `u-${stamp}`,
      role: 'user',
      text,
      attachments: files.map(({ name, mime_type }) => ({ name, mime_type })),
      graph_selection: selection,
    };
    const viewAtSend = loadSeqRef.current; // changes when the user opens another view
    const live = {
      sessionId: activeSessionRef.current,
      user: userMsg,
      agent: createAgentMessage(`a-${stamp}`),
      controller: new AbortController(),
      reset: false,
    };
    requestsRef.current.set(live.agent.id, { text, files, selection });
    while (requestsRef.current.size > MAX_RETAINED_REQUESTS) {
      requestsRef.current.delete(requestsRef.current.keys().next().value);
    }
    streamRef.current = live;
    forceScrollRef.current = true;
    setMessages((prev) => [...prev, userMsg, live.agent]);
    setStreaming({ sessionId: live.sessionId, agentMsgId: live.agent.id });

    try {
      if (!live.sessionId) {
        const created = await createNewSession(uidRef.current);
        live.sessionId = created.session_id;
        if (activeSessionRef.current === '' && loadSeqRef.current === viewAtSend) selectSessionId(created.session_id);
        const optimisticTitle = text ? text.replace(/\s+/g, ' ').slice(0, 64) : created.title;
        if (text) localTitlesRef.current.set(created.session_id, optimisticTitle);
        setSessions((prev) => [
          { ...created, title: optimisticTitle || created.title },
          ...prev.filter((s) => s.session_id !== created.session_id),
        ]);
        if (activeSessionRef.current === created.session_id) setSessionTitle(optimisticTitle || '');
        setStreaming({ sessionId: live.sessionId, agentMsgId: live.agent.id });
      }

      await streamAgentTurn({
        sessionId: live.sessionId,
        userId: uidRef.current,
        message: text,
        attachments: files.map(({ name, mime_type, data_base64 }) => ({ name, mime_type, data_base64 })),
        graphSelection: selection?.id,
        signal: live.controller.signal,
        onEvent: (evt) => handleStreamEvent(live, evt),
      });
      if (live.agent.streaming) {
        live.agent = finalizeInterrupted(live.agent, { aborted: false });
        pushLive(live);
      }
    } catch (err) {
      const aborted = err?.name === 'AbortError';
      if (err?.status === 401) setSignedOut('');
      if (err?.status === 429) refreshAgentInfo(); // the counter in the account panel
      if (live.agent.streaming) {
        if (!aborted) live.agent = { ...live.agent, error: err?.message || 'Eroare de rețea.' };
        live.agent = finalizeInterrupted(live.agent, { aborted });
        pushLive(live);
        announce(aborted ? 'Răspuns oprit.' : 'Răspunsul nu a putut fi finalizat.');
      }
    } finally {
      // Retry is offered only for failed turns; free attachment data otherwise.
      if (!live.agent.error) requestsRef.current.delete(live.agent.id);
      if (streamRef.current === live) streamRef.current = null;
      setStreaming(null);
      if (live.reset) {
        setSessions((prev) => prev.filter((s) => s.session_id !== live.sessionId));
        if (activeSessionRef.current === live.sessionId) startDraft();
        showSnack('Conversația a fost resetată.');
      } else if (live.sessionId) {
        refreshSessions();
      }
    }
  });

  const handleStop = useStableCallback(() => {
    streamRef.current?.controller.abort();
  });

  const handleRetry = useStableCallback((agentMsgId) => {
    if (streamRef.current) {
      showSnack('Agentul încă lucrează la răspunsul anterior.');
      return;
    }
    const idx = messages.findIndex((m) => m.id === agentMsgId);
    if (idx === -1) return;
    const prevUser = idx > 0 && messages[idx - 1].role === 'user' ? messages[idx - 1] : null;
    const req = requestsRef.current.get(agentMsgId) || { text: prevUser?.text || '', files: [], selection: prevUser?.graph_selection };
    if (!req.text && req.files.length === 0) return;
    requestsRef.current.delete(agentMsgId);
    setMessages((prev) => prev.filter((m) => m.id !== agentMsgId && m.id !== prevUser?.id));
    sendPrompt(req.text, { files: req.files, selection: req.selection });
  });

  const handleAppraise = useStableCallback((idOrUrl) => {
    sendPrompt(
      `Evaluează în detaliu proprietatea ${idOrUrl}, compar-o cu piața actuală și generează raportul PDF de evaluare.`
    );
  });

  // ---------------------------------------------------------------------
  // Attachments
  // ---------------------------------------------------------------------

  // Limits are checked against attachments already added *and* files still
  // being read, so overlapping adds (pick + paste + drop) cannot exceed them.
  const handleAddFiles = useStableCallback(async (fileList) => {
    const rejected = [];
    const toRead = [];
    for (const file of fileList) {
      const ext = extensionOf(file.name);
      const type = (file.type || '').toLowerCase();
      const okType = type.startsWith('image/') ? SUPPORTED_IMAGE_TYPES.includes(type) : ACCEPTED_EXTENSIONS.includes(ext);
      const pending = pendingFilesRef.current;
      const count = attachmentsRef.current.length + pending.count;
      const total = attachmentsRef.current.reduce((sum, a) => sum + encodedSize(a.size || 0), 0) + pending.bytes;
      if (!okType) rejected.push(`${file.name}: tip neacceptat`);
      else if (file.size > MAX_FILE_BYTES) rejected.push(`${file.name}: peste 14 MB`);
      else if (total + encodedSize(file.size) > MAX_TOTAL_ENCODED_BYTES) rejected.push(`${file.name}: depășește limita totală de 14 MB`);
      else if (count >= MAX_FILES) rejected.push(`${file.name}: maximum ${MAX_FILES} fișiere`);
      else {
        pending.count += 1;
        pending.bytes += encodedSize(file.size);
        toRead.push(file);
      }
    }
    if (rejected.length) showSnack(`Nu am atașat ${rejected.join('; ')}.`);
    if (!toRead.length) return;

    setReadingFiles((n) => n + toRead.length);
    for (const file of toRead) {
      const ext = extensionOf(file.name);
      try {
        const data_base64 = await fileToBase64(file);
        const att = {
          name: file.name || 'fisier',
          mime_type: file.type || MIME_BY_EXTENSION[ext] || 'application/octet-stream',
          size: file.size,
          data_base64,
        };
        attachmentsRef.current = [...attachmentsRef.current, att];
        setAttachments(attachmentsRef.current);
      } catch {
        showSnack(`Nu am putut citi ${file.name}.`);
      } finally {
        pendingFilesRef.current.count -= 1;
        pendingFilesRef.current.bytes -= encodedSize(file.size);
        setReadingFiles((n) => n - 1);
      }
    }
    focusComposer();
  });

  const handleRemoveAttachment = useStableCallback((idx) => {
    attachmentsRef.current = attachmentsRef.current.filter((_, i) => i !== idx);
    setAttachments(attachmentsRef.current);
  });

  // ---------------------------------------------------------------------
  // Sessions
  // ---------------------------------------------------------------------

  const openRename = useStableCallback((sess) => {
    setRenameValue(sess.title || '');
    setDialog({ type: 'rename', session: sess });
  });

  const openDelete = useStableCallback((sess) => setDialog({ type: 'delete', session: sess }));

  const closeDialog = () => setDialog(null);

  const confirmRename = async (e) => {
    e?.preventDefault();
    const sess = dialog?.session;
    const title = renameValue.trim();
    if (!sess || !title) return;
    setDialogBusy(true);
    try {
      const updated = await renameSessionApi(sess.session_id, title, uidRef.current);
      setSessions((prev) => prev.map((s) => (s.session_id === sess.session_id ? { ...s, title: updated.title } : s)));
      if (sess.session_id === activeSessionRef.current) setSessionTitle(updated.title);
      setDialog(null);
    } catch (err) {
      showSnack(err.message || 'Nu am putut redenumi conversația.');
    } finally {
      setDialogBusy(false);
    }
  };

  const confirmDelete = async () => {
    const sess = dialog?.session;
    if (!sess) return;
    setDialogBusy(true);
    try {
      deletedIdsRef.current.add(sess.session_id);
      if (streamRef.current?.sessionId === sess.session_id) streamRef.current.controller.abort();
      await deleteSessionApi(sess.session_id, uidRef.current);
      setSessions((prev) => prev.filter((s) => s.session_id !== sess.session_id));
      if (sess.session_id === activeSessionRef.current) startDraft();
      setDialog(null);
      showSnack('Conversația a fost ștearsă.');
    } catch (err) {
      deletedIdsRef.current.delete(sess.session_id);
      showSnack(err.message || 'Nu am putut șterge conversația.');
    } finally {
      setDialogBusy(false);
    }
  };

  const handleSelectSession = useStableCallback((sid) => {
    if (sid === activeSessionRef.current && !loadingSession) return;
    loadSession(sid);
  });

  // ---------------------------------------------------------------------
  // Integrations
  // ---------------------------------------------------------------------

  const handleConnectDrive = useStableCallback(() => {
    const loginUrl = agentInfo?.oauth?.login_url || '/api/agent/oauth/start';
    const popup = window.open(loginUrl, 'imobiliare_drive_oauth', 'width=560,height=680');
    if (!popup) {
      showSnack('Browserul a blocat fereastra de conectare Google.', {
        label: 'Deschide',
        onClick: () => window.open(loginUrl, '_blank', 'noopener'),
      });
      return;
    }
    clearInterval(drivePollRef.current);
    drivePollRef.current = setInterval(() => {
      if (popup.closed) {
        clearInterval(drivePollRef.current);
        drivePollRef.current = null;
        refreshAgentInfo({ announceDrive: true });
      }
    }, 800);
  });

  const handleAddMcp = useStableCallback(async (spec) => {
    await addCustomMcpServer(spec, uidRef.current);
    await refreshAgentInfo();
    showSnack('Serverul MCP a fost adăugat.');
  });

  const handleRemoveMcp = useStableCallback(async (name) => {
    await removeCustomMcpServer(name, uidRef.current);
    await refreshAgentInfo();
  });

  const handleSaveProfile = useStableCallback(async (patch) => {
    try {
      const resp = await updateUserProfile(patch, uidRef.current);
      if (resp?.profile) {
        setAgentInfo((prev) =>
          prev
            ? {
                ...prev,
                search_profile: resp.profile,
                active_filter_count: resp.active_filter_count ?? 0,
              }
            : prev
        );
      }
      showSnack('Profilul tău de căutare a fost salvat.');
      return resp?.profile;
    } catch (err) {
      showSnack(err.message || 'Nu am putut salva profilul.');
      throw err;
    }
  });

  const handleResetProfile = useStableCallback(async () => {
    try {
      const resp = await resetUserProfile(uidRef.current);
      if (resp?.profile) {
        setAgentInfo((prev) =>
          prev
            ? {
                ...prev,
                search_profile: resp.profile,
                active_filter_count: resp.active_filter_count ?? 0,
              }
            : prev
        );
      }
      showSnack('Profilul de căutare a fost resetat.');
      return resp?.profile;
    } catch (err) {
      showSnack(err.message || 'Nu am putut reseta profilul.');
      return null;
    }
  });

  const handleSaveAndSearch = useStableCallback(() => {
    setProfileOpen(false);
    sendPrompt(
      'Caută acum pe Imobiliare.ro cele mai bune apartamente care respectă profilul meu de căutare salvat și prezintă top opțiuni.'
    );
  });

  // ---------------------------------------------------------------------
  // Guided setup
  // ---------------------------------------------------------------------

  const applySavedProfile = (resp) => {
    if (!resp?.profile) return;
    setAgentInfo((prev) =>
      prev
        ? {
            ...prev,
            search_profile: resp.profile,
            active_filter_count: resp.active_filter_count ?? 0,
            onboarding: { needed: false },
          }
        : prev
    );
  };

  // Errors reach the setup screen, which offers a retry.
  const handleOnboardingSave = useStableCallback(async (patch) => {
    const resp = await updateUserProfile(patch, uidRef.current);
    applySavedProfile(resp);
    return resp?.profile;
  });

  const handleOnboardingFinish = useStableCallback(({ search, prompt }) => {
    setOnboardingOpen(false);
    if (search && prompt) sendPrompt(prompt);
    else focusComposer();
  });

  // "Mai târziu": not shown again; the same settings stay in the profile.
  const handleOnboardingSkip = useStableCallback(() => {
    setOnboardingOpen(false);
    focusComposer();
    updateUserProfile({ onboarding_completed_at: new Date().toISOString() }, uidRef.current)
      .then(applySavedProfile)
      .catch(() => {});
  });

  const handleStartOnboarding = useStableCallback(() => {
    setProfileOpen(false);
    setOnboardingOpen(true);
  });

  // ---------------------------------------------------------------------
  // Public Studio account
  // ---------------------------------------------------------------------

  const handleCheckout = useStableCallback(async (pack) => {
    setCheckoutPack(pack);
    try {
      const { url } = await startCreditsCheckout(pack);
      goTo(url); // Stripe Checkout, which sends the buyer back to /studio?credite=
    } catch (err) {
      setCheckoutPack('');
      showSnack(err.message || 'Nu am putut porni plata.');
    }
  });

  const handleSignOut = useStableCallback(async () => {
    try {
      await signOut();
    } catch {
      // The cookie expires on its own; the page below starts over either way.
    }
    goTo(window.location.pathname);
  });

  // ---------------------------------------------------------------------
  // Layout
  // ---------------------------------------------------------------------

  // The agent's last turn, as the graph plays it. Older conversations kept only the final focus.
  const lastAgentMsg = messages.findLast((m) => m.role === 'assistant');
  const trace = useMemo(() => {
    if (!lastAgentMsg) return null;
    let steps = lastAgentMsg.tool_calls || [];
    const focus = lastAgentMsg.graph_focus;
    if (!lastAgentMsg.streaming && focus && !steps.some((s) => s.graph_focus)) {
      steps = [...steps, { id: 'final', name: 'graph_focus', label: focus.label, status: 'done', graph_focus: focus }];
    }
    // Ids change when the server's copy replaces the streamed message; the first step's does not.
    return { id: steps[0]?.id || lastAgentMsg.id, live: Boolean(lastAgentMsg.streaming), steps };
  }, [lastAgentMsg?.tool_calls, lastAgentMsg?.streaming, lastAgentMsg?.graph_focus, lastAgentMsg?.id]);

  // What the agent's last turn found: radar channels (one result per radar tab) and talent cards.
  const radarFromAgent = (data) => (data ? { key: `${lastAgentMsg.id}:${data.read_at}`, data } : null);
  const askAboutResult = useStableCallback((text) => {
    setComposerText(text);
    if (!isDesktop) setGraphOpen(false);
    requestAnimationFrame(() => composerRef.current?.focus());
  });
  const rightPanelProps = {
    onSelect: setGraphSelection,
    trace,
    radar: radarFromAgent(lastAgentMsg?.youtube_candidates),
    instagram: radarFromAgent(lastAgentMsg?.instagram_candidates),
    talents: lastAgentMsg?.talents,
    dossier: lastAgentMsg?.dossier ? { key: `${lastAgentMsg.id}:${lastAgentMsg.dossier.kind}:${lastAgentMsg.dossier.id}`, ...lastAgentMsg.dossier } : null,
    onAsk: askAboutResult,
    onNotify: showSnack,
  };

  const graphModalOpen = !isDesktop && graphOpen;
  const streamingHere = Boolean(streaming) && streaming.sessionId === activeSessionId;
  const busyElsewhere = Boolean(streaming) && !streamingHere;
  const newChatDisabled = !activeSessionId && messages.length === 0 && !loadingSession;

  const historyProps = {
    sessions,
    activeSessionId,
    streamingSessionId: streaming?.sessionId,
    newChatDisabled,
    onSelectSession: handleSelectSession,
    onNewSession: startDraft,
    onRenameSession: openRename,
    onDeleteSession: openDelete,
    agentInfo,
    theme,
    onCycleTheme: cycleTheme,
    onBuyCredits: () => setCreditsOpen(true),
    onSignOut: handleSignOut,
  };

  // Google Drive / Gmail tools: the operator's console only, not the public Studio.
  const workspace = agentInfo?.capabilities?.workspace !== false;

  let content;
  if (bootError) {
    content = (
      <div role="alert" className="flex h-full flex-col items-center justify-center pb-16">
        <EmptyState icon={CloudOff} title="Nu mă pot conecta la agent">
          {bootError}
        </EmptyState>
        <Button variant="tonal" icon={RotateCcw} onClick={() => init()}>
          Reîncearcă
        </Button>
      </div>
    );
  } else if (booting || loadingSession) {
    content = <ConversationSkeleton />;
  } else if (messages.length === 0) {
    content = (
      <WelcomeHero
        userName={agentInfo?.user?.name || agentInfo?.user?.email || agentInfo?.oauth?.account_name || agentInfo?.oauth?.account_email}
        onSelectPrompt={sendPrompt}
        disabled={Boolean(streaming)}
        workspace={workspace}
      />
    );
  } else {
    content = (
      <section className="w-full space-y-6 px-4 pb-6 pt-5">
        <h2 id="conversation-heading" className="sr-only">
          Conversație
        </h2>
        {messages.map((msg, idx) => (
          <MessageBubble
            key={msg.id || idx}
            msg={msg}
            onAppraise={handleAppraise}
            onRetry={handleRetry}
          />
        ))}
        <div aria-hidden="true" className="[scroll-initial-target:nearest]" />
      </section>
    );
  }

  if (signedOut !== null) return <SignIn outcome={signedOut} />;

  const packs = agentInfo?.account?.packs || [];

  return (
    <div className="flex h-dvh w-full flex-col overflow-hidden bg-surface pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)] pt-[env(safe-area-inset-top)] text-on-surface">
      <div className="contents" {...inertProps(onboardingOpen)}>
        <a
          href="#content"
          className="sr-only z-[70] rounded-full bg-primary px-4 py-2 text-label-lg text-on-primary focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
        >
          Sari la conversație
        </a>
        <a
          href="#composer-anchor"
          onClick={(e) => {
            e.preventDefault();
            composerRef.current?.focus();
          }}
          className="sr-only z-[70] rounded-full bg-primary px-4 py-2 text-label-lg text-on-primary focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
        >
          Sari la caseta de mesaj
        </a>

        <div className="contents" {...inertProps(graphModalOpen)}>
          <AppBar
            agentInfo={agentInfo}
            theme={theme}
            onCycleTheme={cycleTheme}
            onOpenGraph={isDesktop ? undefined : () => setGraphOpen(true)}
          />
        </div>
        <div className="flex min-h-0 flex-1">
        <div className="contents" {...inertProps(graphModalOpen)}>
          <ChatPanel
            docked={isDesktop}
            collapsed={chatCollapsed}
            onToggleCollapsed={toggleChat}
            width={chatWidth}
            onResize={setChatWidth}
            title={sessionTitle}
            workflow={workflow}
            historyOpen={historyOpen}
            onHistoryChange={setHistoryOpen}
            onNewChat={startDraft}
            newChatDisabled={newChatDisabled}
            historyProps={historyProps}
          >
          <main className="relative min-h-0 flex-1" aria-busy={booting || loadingSession || undefined}>
            <div
              key={viewKey}
              id="content"
              tabIndex={-1}
              ref={scrollRef}
              onScroll={handleScroll}
              className="scroll-thin h-full overflow-y-auto focus-visible:outline-offset-[-2px]"
            >
              {content}
            </div>

            {showJump && messages.length > 0 && (
              <button
                type="button"
                onClick={jumpToLatest}
                aria-label="Mergi la ultimul mesaj"
                data-tooltip="Mergi la ultimul mesaj"
                className={`animate-rise-in absolute left-1/2 flex h-10 w-10 -translate-x-1/2 items-center justify-center rounded-full bg-surface-container-high text-on-surface shadow-elevation-2 transition-colors hover:bg-surface-container-highest ${
                  snack ? 'bottom-20' : 'bottom-3'
                }`}
              >
                <ArrowDown aria-hidden="true" className="h-5 w-5" />
              </button>
            )}

            {/* Top-layer popover; placed in <main> so it sits inside a landmark. */}
            <Snackbar snack={snack} onDismiss={() => setSnack(null)} anchor={snackAnchor} />
          </main>

          <span id="composer-anchor" />
          <Composer
            ref={composerRef}
            rootRef={composerRootRef}
            value={composerText}
            onChange={setComposerText}
            attachments={attachments}
            onAddFiles={handleAddFiles}
            onRemoveAttachment={handleRemoveAttachment}
            onSend={() => sendPrompt()}
            onStop={handleStop}
            isStreaming={streamingHere}
            busyElsewhere={busyElsewhere}
            readingFiles={readingFiles}
            onNotify={showSnack}
            selection={graphSelection}
            onClearSelection={() => setGraphSelection(null)}
          />
          </ChatPanel>
        </div>

        {isDesktop && (
          <RightPanel mode="main" {...rightPanelProps} />
        )}
        </div>
        {!isDesktop && (
<SwipeDrawer side="right" open={graphOpen} onClose={() => setGraphOpen(false)} label="Graful de cunoștințe" width="92dvw">
            <RightPanel mode="modal" {...rightPanelProps} onClose={() => setGraphOpen(false)} />
          </SwipeDrawer>
        )}

        <Dialog
          open={dialog?.type === 'rename'}
          onClose={closeDialog}
          icon={Pencil}
          title="Redenumește conversația"
          actions={
            <>
              <Button variant="text" onClick={closeDialog} disabled={dialogBusy}>
                Anulează
              </Button>
              <Button variant="text" type="submit" form="rename-form" disabled={dialogBusy || !renameValue.trim()}>
                Salvează
              </Button>
            </>
          }
        >
          <form id="rename-form" onSubmit={confirmRename}>
            <label className="block">
              <span className="mb-1 block text-body-sm text-on-surface-variant">Titlu</span>
              <input
                autoFocus
                value={renameValue}
                maxLength={80}
                onChange={(e) => setRenameValue(e.target.value)}
                className="h-14 w-full rounded-lg border border-outline bg-transparent px-4 text-body-lg text-on-surface focus:border-primary focus-visible:outline-offset-0"
              />
            </label>
          </form>
        </Dialog>

        <Dialog
          open={dialog?.type === 'delete'}
          onClose={closeDialog}
          icon={Trash2}
          title="Ștergi conversația?"
          description={`„${dialog?.session?.title || 'Conversație nouă'}” va fi ștearsă definitiv, împreună cu documentele și proprietățile asociate din istoric.`}
          actions={
            <>
              <Button variant="text" onClick={closeDialog} disabled={dialogBusy}>
                Anulează
              </Button>
              <Button variant="text" onClick={confirmDelete} disabled={dialogBusy} className="!text-error hover:!bg-error/8">
                Șterge
              </Button>
            </>
          }
        />

        <Dialog
          open={creditsOpen}
          onClose={() => setCreditsOpen(false)}
          icon={Coins}
          title="Cumpără credite"
          description="1 credit deblochează evaluarea completă și raportul PDF ale unui anunț, timp de 30 de zile. Creditele nu expiră și sunt aceleași ca în extensia Imobiliare Inspector."
          actions={
            <Button variant="text" onClick={() => setCreditsOpen(false)}>
              Închide
            </Button>
          }
        >
          <ul role="list" className="grid gap-2">
            {packs.map((pack) => (
              <li key={pack.id}>
                <button
                  type="button"
                  disabled={Boolean(checkoutPack)}
                  aria-busy={checkoutPack === pack.id || undefined}
                  onClick={() => handleCheckout(pack.id)}
                  className={`flex w-full items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-left transition-colors hover:bg-on-surface/8 disabled:opacity-60 ${
                    pack.recommended ? 'border-primary bg-primary-container/40' : 'border-outline-variant'
                  }`}
                >
                  <span>
                    <span className="block text-title-sm text-on-surface">
                      {pack.credits === 1 ? '1 credit' : `${pack.credits} credite`}
                    </span>
                    {pack.recommended && <span className="text-body-sm text-primary">Cel mai ales</span>}
                  </span>
                  <span className="text-title-sm text-on-surface">
                    {checkoutPack === pack.id ? 'Se deschide plata…' : formatLei(pack.price_ron)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <p className="text-body-sm text-on-surface-variant">Plata se face prin Stripe, care îți cere și datele de facturare.</p>
        </Dialog>

        <UserProfileModal
          open={profileOpen}
          onClose={() => setProfileOpen(false)}
          userId={uidRef.current}
          agentInfo={agentInfo}
          profile={agentInfo?.search_profile}
          onSaveProfile={handleSaveProfile}
          onResetProfile={handleResetProfile}
          onSaveAndSearch={handleSaveAndSearch}
          onConnectDrive={workspace ? handleConnectDrive : undefined}
          onStartOnboarding={handleStartOnboarding}
        />
      </div>

      {onboardingOpen && (
        <Onboarding
          userName={agentInfo?.user?.name || agentInfo?.user?.email || agentInfo?.oauth?.account_name}
          profile={agentInfo?.search_profile}
          onSave={handleOnboardingSave}
          onFinish={handleOnboardingFinish}
          onSkip={handleOnboardingSkip}
        />
      )}

      <TooltipLayer />
      <div role="status" aria-live="polite" className="sr-only">
        {status.message && <span key={status.id}>{status.message}</span>}
      </div>
    </div>
  );
}
