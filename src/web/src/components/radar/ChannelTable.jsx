import React from 'react';
import { ChevronDown } from 'lucide-react';
import { cx } from '../ui.jsx';
import { cadence, capital, compact, pct, score100, sortLabel, usePlatform } from './format.js';
import { Avatar, Decision, PipelineSelect, Trend } from './parts.jsx';

const COLUMNS = [
  ['score', (c) => score100(c.score)],
  ['subs', (c) => (c.subs == null ? 'ascunși' : compact(c.subs))],
  ['views', (c) => compact(c.performance?.views_median)],
  ['vps', (c) => pct(c.performance?.views_per_sub, 0)],
  ['growth', (c) => <Trend ratio={c.growth?.ratio} />],
  ['engagement', (c) => pct(c.performance?.engagement)],
  ['cadence', (c) => cadence(c)],
];
const SHORT = { views: 'Viz. tipice', cadence: 'Pe lună' };
const TH = 'sticky top-0 z-10 whitespace-nowrap bg-surface-container-low text-label-md text-on-surface-variant';

/** Every result on one row; a click on a header sorts. */
export function ChannelTable({ list, sort, onSort, statuses, onOpen, onSave, compared, onCompare, compareFull }) {
  const p = usePlatform();
  return (
    <div role="region" aria-label="Rezultate, tabel" tabIndex={0} className="scroll-thin max-h-[70vh] overflow-auto rounded-2xl border border-outline-variant/70">
      <table className="w-full min-w-[56rem] border-separate border-spacing-0 text-body-sm text-on-surface">
        <caption className="sr-only">{capital(p.theMany)} găsite, cu cifrele citite de pe {p.name} și scorul calculat de WBT</caption>
        <thead>
          <tr>
            <th scope="col" className={cx(TH, 'px-3 py-2 text-left')}>{capital(p.one)}</th>
            <th scope="col" className={cx(TH, 'px-2 py-2 text-left')}>Recomandare</th>
            {COLUMNS.map(([k]) => (
              <th key={k} scope="col" aria-sort={sort.key === k ? (sort.dir === 'asc' ? 'ascending' : 'descending') : undefined} className={cx(TH, 'p-0')}>
                <button type="button" onClick={() => onSort({ key: k, dir: sort.key === k && sort.dir === 'desc' ? 'asc' : 'desc' })}
                  className={cx('flex h-9 w-full items-center justify-end gap-0.5 px-2 hover:text-on-surface', sort.key === k && 'text-on-surface')}>
                  {k === 'vps' ? `Viz. / ${p.subsLow}` : SHORT[k] || sortLabel(k, p)}
                  <ChevronDown aria-hidden="true" className={cx('h-3.5 w-3.5 transition-transform', sort.key !== k && 'opacity-0', sort.key === k && sort.dir === 'asc' && 'rotate-180')} />
                </button>
              </th>
            ))}
            <th scope="col" className={cx(TH, 'px-2 py-2 text-left')}>Pipeline</th>
          </tr>
        </thead>
        <tbody>
          {list.map((c) => (
            <tr key={c.channel_id} className="[&>*]:border-t [&>*]:border-outline-variant/60 hover:bg-on-surface/[0.04]">
              <th scope="row" className="sticky left-0 bg-surface px-3 py-2 text-left font-normal">
                <span className="flex items-center gap-2">
                  <input type="checkbox" checked={compared.includes(c.channel_id)} disabled={compareFull && !compared.includes(c.channel_id)} onChange={() => onCompare(c.channel_id)}
                    aria-label={`Compară „${c.name}”`} className="h-4 w-4 shrink-0 accent-primary" />
                  <Avatar src={c.avatar} className="h-7 w-7" />
                  <button type="button" onClick={() => onOpen(c)} className="max-w-44 truncate text-left text-label-lg hover:text-primary hover:underline">{c.name}</button>
                </span>
              </th>
              <td className="px-2" data-tooltip={c.recommendation?.reason}><Decision rec={c.recommendation} /></td>
              {COLUMNS.map(([k, render]) => <td key={k} className="px-2 text-right tabular-nums">{render(c)}</td>)}
              <td className="px-2"><PipelineSelect c={c} statuses={statuses} onSave={onSave} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
