import React, { useState } from 'react';
import { Search } from 'lucide-react';
import { Button, cx } from '../ui.jsx';
import { compact, day, duration } from './format.js';
import { Segmented } from './parts.jsx';

// The same limits as services/content_analysis.py.
const MAX_CHOSEN = 12;
const LENGTH_MAX_S = 3 * 3600;
const blocked = (u) => (u.views == null ? 'vizualizări ascunse' : !u.duration_s ? 'transmisiune sau premieră' : u.duration_s > LENGTH_MAX_S ? 'peste 3 ore' : '');
const plain = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

/** Pick the videos Gemini will watch. What is picked stays picked when the list is filtered. */
export function VideoPicker({ uploads, value, onChange }) {
  const [text, setText] = useState('');
  const [fmt, setFmt] = useState('all');
  const [order, setOrder] = useState('recent');
  const both = new Set(uploads.map((u) => u.short)).size > 1;
  const full = value.length >= MAX_CHOSEN;
  const list = uploads
    .filter((u) => (fmt === 'all' || u.short === (fmt === 'shorts')) && plain(u.title).includes(plain(text.trim())))
    .sort((a, b) => (order === 'top' ? (b.views || 0) - (a.views || 0) : (b.published || '').localeCompare(a.published || '')));
  const toggle = (id) => onChange(value.includes(id) ? value.filter((x) => x !== id) : [...value, id]);
  return (
    <fieldset className="min-w-0 rounded-2xl bg-surface-container-low p-3">
      <legend className="sr-only">Alege videoclipurile</legend>
      <div className="flex flex-wrap items-center gap-2">
        <label className="relative min-w-0 flex-1 basis-48">
          <span className="sr-only">Caută în titluri</span>
          <Search aria-hidden="true" className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-on-surface-variant" />
          <input type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="Caută în titluri" className="h-9 w-full rounded-lg border border-outline-variant bg-transparent pl-9 pr-3 text-body-md text-on-surface focus:border-primary" />
        </label>
        {both && <Segmented label="Formatul videoclipurilor" value={fmt} onChange={setFmt} options={[{ id: 'all', label: 'Toate' }, { id: 'long', label: 'Long-form' }, { id: 'shorts', label: 'Shorts' }]} />}
        <Segmented label="Ordinea videoclipurilor" value={order} onChange={setOrder} options={[{ id: 'recent', label: 'Cele mai noi' }, { id: 'top', label: 'Cele mai văzute' }]} />
      </div>
      <div className="mt-2 flex min-h-8 flex-wrap items-center gap-x-3 text-body-sm text-on-surface-variant">
        <p role="status" className="flex-1">
          <span className="text-on-surface">{value.length} din maximum {MAX_CHOSEN} alese.</span>{' '}
          {full ? 'Scoate unul ca să alegi altul.' : !value.length ? 'Bifează ce vrei să urmărească Gemini.' : value.length === 1 ? 'Poți analiza și unul singur. Cu mai multe, Gemini le și compară.' : 'Amestecă bune și slabe, de același format, ca să le poată compara.'}
        </p>
        {value.length > 0 && <Button variant="text" size="sm" onClick={() => onChange([])}>Șterge selecția</Button>}
      </div>
      <ul role="list" className="scroll-thin mt-1 max-h-80 divide-y divide-outline-variant/60 overflow-y-auto">
        {list.map((u) => {
          const on = value.includes(u.id);
          const why = blocked(u);
          const off = !on && (full || Boolean(why));
          return (
            <li key={u.id}>
              <label className={cx('flex items-center gap-3 rounded-lg px-2 py-2', off ? 'opacity-50' : 'cursor-pointer hover:bg-on-surface/8', on && 'bg-secondary-container/60')}>
                <input type="checkbox" checked={on} disabled={off} onChange={() => toggle(u.id)} className="h-[18px] w-[18px] shrink-0 accent-primary" />
                <span className="relative h-10 w-[4.5rem] shrink-0 overflow-hidden rounded-md bg-surface-container-high">
                  <img src={`https://i.ytimg.com/vi/${u.id}/default.jpg`} alt="" loading="lazy" referrerPolicy="no-referrer" className="h-full w-full object-cover" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-body-md text-on-surface">{u.title}</span>
                  <span className="block text-body-sm text-on-surface-variant">
                    {[`${compact(u.views)} vizualizări`, u.short ? 'Short' : 'Long-form', duration(u.duration_s), day(u.published), u.collab && 'colaborare', why].filter(Boolean).join(' · ')}
                  </span>
                </span>
              </label>
            </li>
          );
        })}
      </ul>
      {!list.length && <p className="py-3 text-body-sm text-on-surface-variant">Niciun videoclip nu se potrivește.</p>}
    </fieldset>
  );
}
