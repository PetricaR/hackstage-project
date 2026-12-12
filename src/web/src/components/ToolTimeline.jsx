import React, { useId, useState } from 'react';
import { ChevronDown, CircleAlert, CircleCheck, CircleSlash, ListChecks, Lightbulb } from 'lucide-react';
import { MarkdownContent } from '../lib/markdown.jsx';
import { formatDuration } from '../lib/format.js';
import { Spinner, cx } from './ui.jsx';

function prettyJson(value) {
  if (value === undefined || value === null || value === '') return '';
  if (typeof value !== 'string') return JSON.stringify(value, null, 2);
  try {
    return JSON.stringify(JSON.parse(value), null, 2);
  } catch {
    return value; // previews are truncated server-side and may not be valid JSON
  }
}

function StepIcon({ status }) {
  if (status === 'running') return <Spinner className="h-[18px] w-[18px] text-primary" />;
  if (status === 'error') return <CircleAlert aria-hidden="true" className="h-[18px] w-[18px] text-error" />;
  if (status === 'cancelled') return <CircleSlash aria-hidden="true" className="h-[18px] w-[18px] text-on-surface-variant" />;
  return <CircleCheck aria-hidden="true" className="h-[18px] w-[18px] text-success" />;
}

const STATUS_TEXT = {
  running: 'în execuție',
  error: 'eroare',
  cancelled: 'oprit',
  done: 'finalizat',
};

function ToolStep({ tool, last }) {
  const [open, setOpen] = useState(false);
  const detailsId = useId();
  const args = prettyJson(tool.args && Object.keys(tool.args).length ? tool.args : null);
  const response = prettyJson(tool.response_preview);
  const hasDetails = Boolean(args || response);
  const duration = tool.status !== 'running' ? formatDuration(tool.duration_ms) : null;
  const label = tool.label || tool.name;

  return (
    <li className="relative flex gap-3">
      {!last && <span aria-hidden="true" className="absolute bottom-0 left-[11px] top-7 w-px bg-outline-variant" />}
      <span className="relative z-[1] mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-surface">
        <StepIcon status={tool.status} />
      </span>
      <div className={cx('min-w-0 flex-1', !last && 'pb-3')}>
        <button
          type="button"
          disabled={!hasDetails}
          aria-expanded={hasDetails ? open : undefined}
          aria-controls={hasDetails ? detailsId : undefined}
          onClick={() => setOpen((o) => !o)}
          className="-mx-2 flex w-[calc(100%+1rem)] items-start gap-2 rounded-lg px-2 py-1 text-left enabled:hover:bg-on-surface/8"
        >
          <span className="min-w-0 flex-1">
            <span className="block text-label-lg text-on-surface">
              {label}
              <span className="sr-only">, {STATUS_TEXT[tool.status] || STATUS_TEXT.done}</span>
            </span>
            {tool.summary && (
              <span className={cx('block text-body-sm', tool.status === 'error' ? 'text-error' : 'text-on-surface-variant')}>
                {tool.summary}
              </span>
            )}
          </span>
          {duration && <span className="shrink-0 pt-0.5 text-body-sm tabular-nums text-on-surface-variant">{duration}</span>}
          {hasDetails && (
            <ChevronDown
              aria-hidden="true"
              className={cx('mt-0.5 h-4 w-4 shrink-0 text-on-surface-variant transition-transform', open && 'rotate-180')}
            />
          )}
        </button>
        {open && hasDetails && (
          <div id={detailsId} className="mt-2 space-y-2">
            <p className="font-mono text-body-sm text-on-surface-variant">{tool.name}</p>
            {args && (
              <div>
                <p className="mb-1 text-label-md text-on-surface-variant">Parametri</p>
                <pre tabIndex={0} className="scroll-thin max-h-48 overflow-auto rounded-xl bg-surface-container p-3 font-mono text-body-sm text-on-surface">
                  {args}
                </pre>
              </div>
            )}
            {response && (
              <div>
                <p className="mb-1 text-label-md text-on-surface-variant">Răspuns (previzualizare)</p>
                <pre tabIndex={0} className="scroll-thin max-h-60 overflow-auto rounded-xl bg-surface-container p-3 font-mono text-body-sm text-on-surface">
                  {response}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>
    </li>
  );
}

function liveStatus({ tools, thoughts, hasText }) {
  const running = [...tools].reverse().find((t) => t.status === 'running');
  if (running) return `Rulează: ${running.label || running.name}`;
  if (hasText) return 'Scrie răspunsul…';
  if (tools.length > 0) return 'Analizează rezultatele…';
  if (thoughts) return 'Se gândește…';
  return 'Pregătește pașii…';
}

/**
 * The agent's working trace for one turn: reasoning plus tool calls, collapsed
 * behind a single status row so the answer stays the focus.
 */
export function AgentActivity({ thoughts, toolCalls, streaming, hasText, durationMs }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const tools = toolCalls || [];
  if (!thoughts && tools.length === 0) return null;

  const failed = tools.filter((t) => t.status === 'error').length;
  const stepsLabel = tools.length === 1 ? '1 pas' : `${tools.length} pași`;
  const summary = streaming
    ? liveStatus({ tools, thoughts, hasText })
    : [thoughts ? 'Raționament' : null, tools.length ? stepsLabel : null].filter(Boolean).join(' și ');

  return (
    <div className="overflow-hidden rounded-2xl border border-outline-variant/75 bg-surface-container-low/60">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((o) => !o)}
        className="flex min-h-11 w-full items-center gap-3 px-4 py-2 text-left transition-colors hover:bg-on-surface/8"
      >
        <span className="flex h-5 w-5 shrink-0 items-center justify-center">
          {streaming ? (
            <Spinner className="h-[18px] w-[18px] text-primary" />
          ) : failed ? (
            <CircleAlert aria-hidden="true" className="h-[18px] w-[18px] text-error" />
          ) : tools.length ? (
            <ListChecks aria-hidden="true" className="h-[18px] w-[18px] text-on-surface-variant" />
          ) : (
            <Lightbulb aria-hidden="true" className="h-[18px] w-[18px] text-on-surface-variant" />
          )}
        </span>
        <span className={cx('min-w-0 flex-1 truncate text-label-lg', streaming ? 'shimmer-text' : 'text-on-surface-variant')}>
          {summary}
          {!streaming && failed > 0 && <span className="text-error"> · {failed} cu erori</span>}
        </span>
        {!streaming && durationMs ? (
          <span className="shrink-0 text-body-sm tabular-nums text-on-surface-variant">{formatDuration(durationMs)}</span>
        ) : null}
        <ChevronDown
          aria-hidden="true"
          className={cx('h-[18px] w-[18px] shrink-0 text-on-surface-variant transition-transform duration-200', open && 'rotate-180')}
        />
      </button>

      {open && (
        <div id={panelId} className="space-y-4 border-t border-outline-variant/75 bg-surface/50 px-4 py-3">
          {thoughts && (
            <section>
              <h3 className="mb-1.5 text-label-md text-on-surface-variant">Raționament</h3>
              <div className="scroll-thin max-h-72 overflow-y-auto pr-1">
                <MarkdownContent text={thoughts} compact />
              </div>
            </section>
          )}
          {tools.length > 0 && (
            <section>
              <h3 className="mb-2 text-label-md text-on-surface-variant">Unelte folosite</h3>
              <ol>
                {tools.map((tc, idx) => (
                  <ToolStep key={tc.id || `${tc.name}-${idx}`} tool={tc} last={idx === tools.length - 1} />
                ))}
              </ol>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
