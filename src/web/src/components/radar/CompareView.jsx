import React from 'react';
import { ArrowLeft, X } from 'lucide-react';
import { Button, IconButton, cx } from '../ui.jsx';
import { CHECKS, cadence, compact, daysAgo, nicheLabel, pct, score100 } from './format.js';
import { Avatar, CheckIcon, Decision, Spark, Trend, rangeNote } from './parts.jsx';

// [label, shown, value to compare (higher is better)]
const ROWS = [
  ['Scor WBT', (c) => `${score100(c.score)}/100`, (c) => c.score],
  ['Abonați', (c) => (c.subs == null ? 'ascunși' : compact(c.subs)), (c) => c.subs],
  ['Vizualizări tipice', (c) => compact(c.performance?.views_median), (c) => c.performance?.views_median],
  ['Interval tipic', (c) => rangeNote(c.stats) || '–'],
  ['Vizualizări / abonați', (c) => pct(c.performance?.views_per_sub, 0), (c) => c.performance?.views_per_sub],
  ['Trend', (c) => <Trend ratio={c.growth?.ratio} />, (c) => c.growth?.ratio],
  ['Engagement', (c) => pct(c.performance?.engagement), (c) => c.performance?.engagement],
  ['Încărcări / lună', (c) => cadence(c), (c) => c.growth?.cadence_per_month],
  ['Ultima încărcare', (c) => daysAgo(c.growth?.last_upload_days)],
  ['Format', (c) => (c.format === 'Shorts' ? 'Shorts' : 'Long-form')],
  ['Nișă', (c) => (c.families || []).slice(0, 2).map(nicheLabel).join(', ') || '–'],
  ['Colaborări văzute', (c) => c.checks?.disclosure?.commercial ?? '–', (c) => c.checks?.disclosure?.commercial],
  ['Branduri', (c) => (c.brands || []).map((b) => b.name).join(', ') || '–'],
  ['Agenție', (c) => c.checks?.agency?.label || '–'],
  ...CHECKS.map(([k, label]) => [label, (c) => {
    const ch = c.checks?.[k] || { status: 'unknown', label: 'Neverificat' };
    return <span className="flex items-start gap-1.5"><CheckIcon status={ch.status} /><span>{ch.label}</span></span>;
  }]),
  ['Contact', (c) => c.contacts?.email || (c.contacts?.instagram ? `Instagram @${c.contacts.instagram}` : '–')],
];

export function CompareView({ channels, onBack, onRemove, onOpen }) {
  return (
    <div className="space-y-3">
      <Button variant="text" size="sm" icon={ArrowLeft} onClick={onBack}>Înapoi la rezultate</Button>
      <div role="region" aria-label="Comparație" tabIndex={0} className="scroll-thin overflow-x-auto rounded-2xl border border-outline-variant/70">
        <table className="w-full border-separate border-spacing-0 text-body-md text-on-surface" style={{ minWidth: `${9 + channels.length * 11}rem` }}>
          <caption className="sr-only">Canalele alese, unul lângă altul</caption>
          <thead>
            <tr>
              <td className="w-36" />
              {channels.map((c) => (
                <th key={c.channel_id} scope="col" className="space-y-1.5 p-3 text-left align-top font-normal">
                  <span className="flex items-center gap-2">
                    <Avatar src={c.avatar} className="h-9 w-9" />
                    <button type="button" onClick={() => onOpen(c)} className="min-w-0 flex-1 truncate text-left text-title-sm hover:text-primary">{c.name}</button>
                    <IconButton size="sm" icon={X} label={`Scoate „${c.name}” din comparație`} onClick={() => onRemove(c.channel_id)} />
                  </span>
                  <span className="block"><Decision rec={c.recommendation} /></span>
                  <Spark values={c.stats?.spark} short={c.format === 'Shorts'} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROWS.map(([label, show, value]) => {
              const vals = value ? channels.map(value) : [];
              const known = vals.filter((v) => v != null);
              const best = known.length > 1 && new Set(known).size > 1 ? Math.max(...known) : null;
              return (
                <tr key={label} className="[&>*]:border-t [&>*]:border-outline-variant/60">
                  <th scope="row" className="sticky left-0 bg-surface px-3 py-2 text-left align-top text-body-sm text-on-surface-variant">{label}</th>
                  {channels.map((c, i) => {
                    const top = best != null && vals[i] === best;
                    return (
                      <td key={c.channel_id} className={cx('px-3 py-2 align-top tabular-nums', top && 'font-bold')}>
                        {show(c)}{top && <span className="sr-only"> (cel mai mare)</span>}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="text-label-sm text-on-surface-variant">Îngroșat: cea mai mare valoare din rând.</p>
    </div>
  );
}
