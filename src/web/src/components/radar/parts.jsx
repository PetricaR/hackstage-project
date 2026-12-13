import React, { useState } from 'react';
import { ArrowDownRight, ArrowRight, ArrowUpRight, CircleAlert, CircleCheck, CircleHelp, CircleX, UserRound } from 'lucide-react';
import { cx } from '../ui.jsx';
import { CHECKS, DECISION_TONE, compact, times, trendOf } from './format.js';

export function useAsync() {
  const [state, setState] = useState({ busy: false, error: '' });
  const run = async (fn) => {
    setState({ busy: true, error: '' });
    try {
      const out = await fn();
      setState({ busy: false, error: '' });
      return out;
    } catch (err) {
      setState({ busy: false, error: err.name === 'AbortError' ? '' : err.message || String(err) });
      return null;
    }
  };
  return [state, run];
}

export function Notice({ children }) {
  return <p className="rounded-xl bg-surface-container px-3 py-2 text-body-sm text-on-surface-variant">{children}</p>;
}

export function ErrorLine({ error }) {
  return error ? <p role="alert" className="rounded-xl bg-error-container px-3 py-2 text-body-sm text-on-error-container">{error}</p> : null;
}

export function Segmented({ label, value, options, onChange }) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex max-w-full overflow-x-auto rounded-full border border-outline p-0.5 [scrollbar-width:none]">
      {options.map((o) => (
        <button key={o.id} type="button" role="radio" aria-checked={value === o.id} aria-label={o.icon ? o.label : undefined} data-tooltip={o.icon ? o.label : o.hint}
          onClick={() => onChange(o.id)}
          className={cx('inline-flex h-8 shrink-0 items-center whitespace-nowrap rounded-full px-3 text-label-lg transition-colors',
            value === o.id ? 'bg-secondary-container text-on-secondary-container' : 'text-on-surface-variant hover:bg-on-surface/8')}>
          {o.icon ? <o.icon aria-hidden="true" className="h-4 w-4" /> : o.label}
        </button>
      ))}
    </div>
  );
}

export function Chip({ selected, onClick, children, ...rest }) {
  return (
    <button type="button" aria-pressed={selected} onClick={onClick} {...rest}
      className={cx('inline-flex h-8 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg border px-3 text-label-lg transition-colors disabled:opacity-40',
        selected ? 'border-transparent bg-secondary-container text-on-secondary-container' : 'border-outline-variant text-on-surface-variant hover:bg-on-surface/8')}>
      {children}
    </button>
  );
}

export function Avatar({ src, className = 'h-11 w-11' }) {
  const [broken, setBroken] = useState(null); // Instagram's picture links expire: fall back to the icon
  return (
    <span className={cx('relative block shrink-0 overflow-hidden rounded-full bg-surface-container-high', className)}>
      {src && src !== broken ? (
        <img src={src} alt="" loading="lazy" referrerPolicy="no-referrer" onError={() => setBroken(src)} className="h-full w-full object-cover" />
      ) : (
        <UserRound aria-hidden="true" className="absolute left-1/2 top-1/2 h-1/2 w-1/2 -translate-x-1/2 -translate-y-1/2 text-on-surface-variant/60" />
      )}
    </span>
  );
}

export function Decision({ rec }) {
  return rec?.decision ? <span className={cx('shrink-0 rounded-md px-2 py-0.5 text-label-md', DECISION_TONE[rec.decision])}>{rec.decision}</span> : null;
}

const TREND = { up: [ArrowUpRight, 'text-success', 'în creștere'], down: [ArrowDownRight, 'text-error', 'în scădere'], flat: [ArrowRight, 'text-on-surface-variant', 'stabil'] };
export function Trend({ ratio }) {
  const t = TREND[trendOf(ratio)];
  if (!t) return '–';
  const [Icon, tone, label] = t;
  return (
    <span className="inline-flex items-center gap-0.5">
      {times(ratio)}
      <Icon aria-hidden="true" className={cx('h-4 w-4', tone)} />
      <span className="sr-only">{label}</span>
    </span>
  );
}

export function Stat({ label, value, note, tooltip }) {
  return (
    <div className="min-w-0" data-tooltip={tooltip}>
      <dt className="truncate text-label-sm text-on-surface-variant">{label}</dt>
      <dd className="truncate text-title-md text-on-surface">{value}</dd>
      {note && <dd className="text-label-sm text-on-surface-variant">{note}</dd>}
    </div>
  );
}

const CHECK_ICON = { green: [CircleCheck, 'text-success'], yellow: [CircleAlert, 'text-on-warning-container'], red: [CircleX, 'text-error'], unknown: [CircleHelp, 'text-outline'] };
export function CheckIcon({ status }) {
  const [Icon, tone] = CHECK_ICON[status] || CHECK_ICON.unknown;
  return <Icon aria-hidden="true" className={cx('mt-px h-4 w-4 shrink-0', tone)} />;
}

/** One line when all is well; otherwise only what needs a look, in words. */
export function ChecksSummary({ checks = {} }) {
  const open = CHECKS.map(([k, label]) => [k, label, checks[k] || { status: 'unknown', label: 'Neverificat' }]).filter(([, , ch]) => ch.status !== 'green');
  if (!open.length) {
    return (
      <p className="flex items-start gap-1.5 text-body-sm text-on-surface-variant">
        <CheckIcon status="green" /> Toate cele {CHECKS.length} verificări trecute
      </p>
    );
  }
  return (
    <ul role="list" aria-label="De verificat" className="space-y-0.5 text-body-sm text-on-surface">
      {open.map(([k, label, ch]) => (
        <li key={k} className="flex items-start gap-1.5">
          <CheckIcon status={ch.status} />
          <span>{label}: {ch.label}</span>
        </li>
      ))}
    </ul>
  );
}

/** The last uploads as small bars, oldest first. Decorative: the figures stand next to it. */
export function Spark({ values = [], short, className = 'h-8' }) {
  if (values.length < 4) return null;
  const top = axisTop(values);
  return (
    <div aria-hidden="true" className={cx('flex items-end gap-0.5', className)}>
      {values.map((v, i) => (
        <span key={i} className={cx('max-w-2 flex-1 rounded-t-sm', short ? 'bg-viz-2' : 'bg-viz-1')} style={{ height: `${Math.max(4, Math.min(1, v / top) * 100)}%` }} />
      ))}
    </div>
  );
}

/** One viral upload would flatten all the others: past 3× the 90th percentile, the axis stops and the bar is marked. */
export function axisTop(values) {
  const s = [...values].sort((a, b) => a - b);
  const max = s[s.length - 1] || 1;
  const p90 = s[Math.floor((s.length - 1) * 0.9)] || 1;
  return max > 3 * p90 ? p90 * 1.5 : max;
}

/** Status in the pipeline: adds the channel, or moves it. */
export function PipelineSelect({ c, statuses, onSave, disabled }) {
  const [busy, setBusy] = useState(false);
  const current = c.pipeline?.status || '';
  const change = async (e) => {
    if (!e.target.value) return;
    setBusy(true);
    try {
      await onSave(c, e.target.value);
    } finally {
      setBusy(false);
    }
  };
  return (
    <label className="inline-flex min-w-0 items-center">
      <span className="sr-only">Pipeline pentru „{c.name}”</span>
      <select value={current} disabled={busy || disabled} onChange={change}
        className={cx('h-8 max-w-full rounded-full border px-2.5 text-label-md disabled:opacity-60',
          current ? 'border-transparent bg-primary-container text-on-primary-container' : 'border-outline bg-transparent text-primary')}>
        {!current && <option value="">+ Pipeline</option>}
        {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
      </select>
    </label>
  );
}

export const rangeNote = (st) => (st?.views_low != null ? `${compact(st.views_low)} – ${compact(st.views_high)}` : null);
