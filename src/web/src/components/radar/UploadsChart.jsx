import React, { useState } from 'react';
import { cx } from '../ui.jsx';
import { compact, day, interactionsOf, num, postUrl, usePlatform } from './format.js';
import { axisTop } from './parts.jsx';

/** Views of each upload read, oldest first. The table under it has the same data, so the bars stay out of the tab order. */
export function UploadsChart({ uploads, median, metric = 'views' }) {
  const p = usePlatform();
  const [hover, setHover] = useState(null);
  // Feed posts have no public views: there the bars are likes + comments.
  const value = metric === 'views' ? (u) => u.views : interactionsOf;
  const vs = uploads.filter((u) => value(u) != null && u.published).sort((a, b) => a.published.localeCompare(b.published));
  if (vs.length < 2) return <p className="text-body-sm text-on-surface-variant">Prea puține {p.uploads} pentru un grafic.</p>;
  const top = axisTop(vs.map(value));
  const cut = vs.some((u) => value(u) > top);
  const both = new Set(vs.map((u) => u.short)).size > 1;
  const u = hover == null ? null : vs[hover];
  const at = hover == null ? 0 : ((hover + 0.5) / vs.length) * 100;
  return (
    <figure>
      <div className="relative pr-14">
        <div aria-hidden="true" className="relative flex h-44 items-stretch gap-0.5 border-b border-outline-variant" onMouseLeave={() => setHover(null)}>
          {median != null && median < top && (
            <div className="pointer-events-none absolute inset-x-0 border-t border-on-surface-variant/60" style={{ bottom: `${(median / top) * 100}%` }}>
              <span className="absolute left-full ml-1.5 -translate-y-1/2 whitespace-nowrap text-label-sm text-on-surface">{compact(median)}</span>
            </div>
          )}
          {vs.map((v, i) => (
            <a key={v.id} href={postUrl(v)} target="_blank" rel="noopener noreferrer" tabIndex={-1} onMouseEnter={() => setHover(i)}
              className={cx('relative flex min-w-0 flex-1 items-end justify-center', hover === i && 'bg-on-surface/8')}>
              <span className={cx('w-full max-w-4 rounded-t', v.short ? 'bg-viz-2' : 'bg-viz-1')} style={{ height: `${Math.max(1, Math.min(1, value(v) / top) * 100)}%` }} />
              {value(v) > top && <span className="absolute inset-x-0 top-1 mx-auto h-0.5 max-w-4 bg-surface" />}
            </a>
          ))}
        </div>
        {u && (
          <div className="pointer-events-none absolute bottom-full z-20 mb-1 w-56 rounded-lg bg-inverse-surface px-3 py-2 text-body-sm text-inverse-on-surface shadow-elevation-2"
            style={{ left: `${at}%`, transform: `translateX(-${at}%)` }}>
            <p className="text-title-sm">{num(value(u))} {metric === 'views' ? 'vizualizări' : 'interacțiuni'}</p>
            <p className="line-clamp-2">{u.title}</p>
            <p className="opacity-80">{day(u.published)} · {p.formats[u.short ? 1 : 0]}{u.collab ? ' · colaborare' : ''}</p>
          </div>
        )}
        <div aria-hidden="true" className="mt-1 flex justify-between text-label-sm text-on-surface-variant">
          <span>{day(vs[0].published)}</span>
          <span>{day(vs[vs.length - 1].published)}</span>
        </div>
      </div>
      <figcaption className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-body-sm text-on-surface-variant">
        {both && [['bg-viz-1', p.formats[0]], ['bg-viz-2', p.formats[1]]].map(([tone, label]) => (
          <span key={label} className="inline-flex items-center gap-1.5"><span aria-hidden="true" className={cx('h-2.5 w-2.5 rounded-sm', tone)} />{label}</span>
        ))}
        {median != null && <span>Linia: mediana</span>}
        <span>{p.id === 'youtube' ? 'Clipurile' : 'Postările'} din ultimele zile încă strâng {metric === 'views' ? 'vizualizări' : 'interacțiuni'}</span>
        {cut && <span>Barele tăiate depășesc scara ({compact(Math.round(top))})</span>}
      </figcaption>
    </figure>
  );
}
