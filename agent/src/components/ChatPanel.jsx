import React, { createContext, useContext, useEffect, useRef, useState } from 'react';
import { ChevronsLeft, ChevronsRight, History, MessageSquare, PanelLeftClose, PanelLeftOpen, Plus, SquarePen } from 'lucide-react';
import { inertProps } from '../lib/hooks.js';
import { Sidebar } from './Sidebar.jsx';
import { IconButton, cx } from './ui.jsx';

export const CHAT_WIDTH = { min: 340, max: 900 };
export const clampChatWidth = (px) =>
  Math.round(Math.min(CHAT_WIDTH.max, Math.max(CHAT_WIDTH.min, Number(px) || CHAT_WIDTH.min)));
// Until the user drags the edge: 30% of the window, so chat and graph keep their proportions.
const autoChatWidth = () => clampChatWidth(Math.min(window.innerWidth * 0.3, 540));
const wideChatWidth = () => clampChatWidth(window.innerWidth * 0.5);

// Same order as STEPS in wbt_agent/workflow.py.
const STEP_ORDER = ['brief', 'audit', 'influence_map', 'talents', 'strategy', 'campaign', 'report'];
const STEP_STATUS = {
  todo: { text: 'Urmează', bar: 'bg-on-surface/12' },
  running: { text: 'În lucru', bar: 'bg-primary/50 motion-safe:animate-pulse' },
  needs_input: { text: 'Așteaptă răspunsul tău', bar: 'bg-on-warning-container/60' },
  done: { text: 'Gata', bar: 'bg-primary' },
  skipped: { text: 'Sărit', bar: 'bg-outline-variant' },
};

/** Where the conversation is on the way from brief to report. Hidden until the first step starts. */
export function WorkflowProgress({ workflow }) {
  const steps = STEP_ORDER.map((id) => workflow?.steps?.[id]).filter(Boolean);
  if (!steps.some((s) => s.status !== 'todo')) return null;
  const open = (s) => s.status === 'running' || s.status === 'needs_input';
  let index = steps.findIndex(open);
  if (index === -1) {
    // A single module can be done on its own: what comes next is after it, not back at the brief.
    const last = steps.findLastIndex((s) => s.status !== 'todo');
    index = steps.findIndex((s, i) => i > last && s.status === 'todo');
    if (index === -1) index = steps.findIndex((s) => s.status === 'todo');
  }
  const finished = index === -1;
  if (finished) index = steps.length - 1;
  const current = steps[index];

  return (
    <section aria-label="Progresul campaniei" className="px-4 pb-3">
      <ol className="flex gap-1">
        {steps.map((s) => {
          const meta = STEP_STATUS[s.status] || STEP_STATUS.todo;
          return (
            <li key={s.id} data-tooltip={`${s.title}: ${meta.text}`} className="flex-1 py-1.5">
              <span className={cx('block h-1 rounded-full', meta.bar)} />
              <span className="sr-only">{`${s.title}: ${meta.text}`}</span>
            </li>
          );
        })}
      </ol>
      <div className="flex min-h-5 items-center justify-between gap-2 text-body-sm text-on-surface-variant">
        <span className="truncate">
          {finished ? (
            'Toți pașii sunt parcurși'
          ) : (
            <>
              Pasul {index + 1} din {steps.length}: <span className="font-medium text-on-surface">{current.title}</span>
            </>
          )}
        </span>
        {current.status === 'needs_input' && (
          <span className="shrink-0 rounded-full bg-warning-container px-2 py-0.5 text-label-sm text-on-warning-container">
            {STEP_STATUS.needs_input.text}
          </span>
        )}
      </div>
    </section>
  );
}

function ResizeHandle({ width, onResize }) {
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    if (!dragging) return undefined;
    const move = (e) => onResize(clampChatWidth(e.clientX));
    const stop = () => setDragging(false);
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', stop);
    window.addEventListener('pointercancel', stop);
    return () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', stop);
      window.removeEventListener('pointercancel', stop);
    };
  }, [dragging, onResize]);

  return (
    <>
      <div
        role="separator"
        tabIndex={0}
        aria-orientation="vertical"
        aria-label="Lățimea panoului de chat"
        data-tooltip={dragging ? undefined : 'Trage pentru a lărgi chat-ul'}
        aria-valuemin={CHAT_WIDTH.min}
        aria-valuemax={CHAT_WIDTH.max}
        aria-valuenow={width}
        onPointerDown={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDoubleClick={() => onResize(null)}
        onKeyDown={(e) => {
          const step = { ArrowLeft: -24, ArrowRight: 24 }[e.key];
          if (!step) return;
          e.preventDefault();
          onResize(clampChatWidth(width + step));
        }}
        className={cx(
          'group absolute -right-1.5 top-0 z-30 flex h-full w-3 cursor-col-resize touch-none items-center justify-center'
        )}
      >
        <span
          aria-hidden="true"
          className={cx(
            'h-12 w-1.5 rounded-full transition-colors',
            dragging ? 'bg-primary' : 'bg-outline-variant group-hover:bg-primary/60 group-focus-visible:bg-primary/60'
          )}
        />
      </div>
      {/* Covers the graph's iframe, which would otherwise swallow the pointer mid-drag. */}
      {dragging && <div className="fixed inset-0 z-20 cursor-col-resize" />}
    </>
  );
}

const ChatToolsContext = createContext(null);

/**
 * The row under the message box: new chat and history on the left, the panel's
 * width and visibility on the right, the disclaimer in between.
 * Outside a ChatPanel it shows the disclaimer alone.
 */
export function ChatToolbar({ note }) {
  const t = useContext(ChatToolsContext);
  const noteEl = <p className="min-w-0 truncate text-center text-label-sm font-normal text-on-surface-variant">{note}</p>;
  if (!t) return <div className="mt-1.5">{noteEl}</div>;
  return (
    <div
      role="toolbar"
      aria-label="Acțiuni chat"
      className="mt-1 grid grid-cols-[minmax(max-content,1fr)_minmax(0,auto)_minmax(max-content,1fr)] items-center gap-1"
    >
      <div className="flex items-center gap-0.5">
        <button
          type="button"
          onClick={t.newChatDisabled ? undefined : t.onNewChat}
          aria-disabled={t.newChatDisabled ? 'true' : undefined}
          aria-label="Conversație nouă"
          data-tooltip="Conversație nouă"
          className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-2 text-label-md text-on-surface-variant hover:bg-on-surface/8 hover:text-on-surface aria-disabled:cursor-default aria-disabled:text-on-surface/38 aria-disabled:hover:bg-transparent"
        >
          <Plus aria-hidden="true" className="h-4 w-4" />
          Nou
        </button>
        <IconButton
          ref={t.historyButtonRef}
          size="sm"
          icon={History}
          label="Istoricul conversațiilor"
          aria-expanded={t.historyOpen}
          onClick={() => t.onHistoryChange(true)}
        />
      </div>
      {noteEl}
      <div className="flex items-center justify-end gap-0.5">
        {t.docked && (
          <>
            <IconButton
              size="sm"
              icon={t.wide ? ChevronsLeft : ChevronsRight}
              label={t.wide ? 'Micșorează chat-ul' : 'Lărgește chat-ul'}
              onClick={() => t.onResize(t.wide ? null : wideChatWidth())}
            />
            <IconButton size="sm" icon={PanelLeftClose} label="Ascunde chat-ul" aria-expanded onClick={t.onToggleCollapsed} />
          </>
        )}
      </div>
    </div>
  );
}

/**
 * The whole chat as one left panel: header, campaign progress, conversation, composer.
 * Past conversations open over it, so there is never a second sidebar.
 * `docked` is the desktop panel beside the graph; otherwise the chat fills the screen.
 */
export function ChatPanel({
  docked,
  collapsed,
  onToggleCollapsed,
  width: chosenWidth,
  onResize,
  title,
  workflow,
  historyOpen,
  onHistoryChange,
  onNewChat,
  newChatDisabled,
  historyProps,
  children,
}) {
  const historyRef = useRef(null);
  const historyButtonRef = useRef(null);
  const wasOpen = useRef(false);
  const hidden = docked && collapsed;
  const [autoWidth, setAutoWidth] = useState(autoChatWidth);
  const width = chosenWidth ?? autoWidth;
  const wide = width > autoWidth + 40;

  useEffect(() => {
    const measure = () => setAutoWidth(autoChatWidth());
    window.addEventListener('resize', measure);
    return () => window.removeEventListener('resize', measure);
  }, []);

  useEffect(() => {
    if (historyOpen) historyRef.current?.querySelector('button')?.focus();
    else if (wasOpen.current && (!document.activeElement || document.activeElement === document.body)) {
      historyButtonRef.current?.focus();
    }
    wasOpen.current = historyOpen;
  }, [historyOpen]);

  const tools = { docked, wide, historyOpen, onHistoryChange, onNewChat, newChatDisabled, onResize, onToggleCollapsed, historyButtonRef };

  return (
    <>
      {hidden && (
        <div className="flex h-full w-14 shrink-0 flex-col items-center justify-end gap-1 border-r border-outline-variant/50 bg-surface-container-low py-2">
          <IconButton
            icon={SquarePen}
            label="Conversație nouă"
            onClick={() => {
              onToggleCollapsed();
              onNewChat();
            }}
          />
          <IconButton icon={PanelLeftOpen} label="Arată chat-ul" aria-expanded={false} onClick={onToggleCollapsed} />
        </div>
      )}

      {/* Kept mounted while collapsed: the draft, the stream and the scroll position survive. */}
      <div
        className={cx(
          'relative h-full min-w-0 bg-surface',
          hidden ? 'invisible w-0 overflow-hidden' : docked ? 'shrink-0 border-r border-outline-variant/50' : 'flex-1'
        )}
        style={docked && !hidden ? { width } : undefined}
        {...inertProps(hidden)}
      >
        <div
          className="flex h-full flex-col"
          style={docked ? { width: hidden ? width : '100%' } : undefined}
          {...inertProps(historyOpen)}
        >
          <div className="shrink-0 border-b border-outline-variant/40">
            <div className="flex h-12 items-center pl-4 pr-4">
              <MessageSquare aria-hidden="true" className="mr-2.5 h-[18px] w-[18px] shrink-0 text-on-surface-variant" />
              <h1 className="min-w-0 flex-1 truncate text-title-sm font-semibold text-on-surface">{title || 'Asistent de campanie'}</h1>
            </div>
            <WorkflowProgress workflow={workflow} />
          </div>
          <ChatToolsContext.Provider value={tools}>{children}</ChatToolsContext.Provider>
        </div>

        {historyOpen && (
          <div
            ref={historyRef}
            role="dialog"
            aria-label="Istoricul conversațiilor"
            className="animate-rise-in absolute inset-0 z-10"
            onKeyDown={(e) => {
              if (e.key === 'Escape' && !e.defaultPrevented) onHistoryChange(false);
            }}
          >
            <Sidebar mode="modal" {...historyProps} onClose={() => onHistoryChange(false)} />
          </div>
        )}

        {docked && !hidden && <ResizeHandle width={width} onResize={onResize} />}
      </div>
    </>
  );
}
