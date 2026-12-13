import React, { useState } from 'react';
import { Download, Workflow } from 'lucide-react';
import { PROSPECTS_CSV_URL } from '../../lib/api.js';
import { Button, EmptyState } from '../ui.jsx';
import { compact, dateTime, daysAgo, pct, usePlatform } from './format.js';
import { Avatar, Chip, Decision, ErrorLine, Trend } from './parts.jsx';

/** Followed channels by stage. `data` is the answer of /api/prospects, kept by the shell. */
export function Pipeline({ data, error, statuses, onMove, onNote, onOpen, onDiscover }) {
  const platform = usePlatform();
  const [only, setOnly] = useState('');
  const [text, setText] = useState('');
  const all = data?.prospects || [];
  const v = data?.validation;
  const q = text.trim().toLocaleLowerCase('ro');
  const list = all.filter((p) => (!only || p.status === only) && (!q || `${p.name || ''} ${p.handle || ''} ${p.notes.map((n) => n.text).join(' ')}`.toLocaleLowerCase('ro').includes(q)));
  return (
    <div className="space-y-4">
      <ErrorLine error={error} />
      {data && all.length === 0 && (
        <EmptyState icon={Workflow} title="Pipeline gol">
          Alege un status pe cardul unui {platform.one} și apare aici, cu notele echipei.
          <span className="mt-4 block"><Button variant="tonal" onClick={onDiscover}>Descoperă {platform.many}</Button></span>
        </EmptyState>
      )}
      {all.length > 0 && (
        <>
          <div className="flex flex-wrap items-center gap-1.5">
            <Chip selected={!only} onClick={() => setOnly('')}>Toate <span className="opacity-70">{all.length}</span></Chip>
            {statuses.map((s) => {
              const n = all.filter((p) => p.status === s).length;
              return n ? <Chip key={s} selected={only === s} onClick={() => setOnly(only === s ? '' : s)}>{s} <span className="opacity-70">{n}</span></Chip> : null;
            })}
            <div className="ml-auto flex items-center gap-2">
              <label>
                <span className="sr-only">Caută în pipeline</span>
                <input type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder="Caută nume sau notă" className="h-9 w-48 rounded-full border border-outline-variant bg-transparent px-4 text-body-md text-on-surface focus:border-primary" />
              </label>
              <a href={platform.id === 'youtube' ? PROSPECTS_CSV_URL : `${PROSPECTS_CSV_URL}?platform=${platform.id}`} className="inline-flex h-9 items-center gap-1.5 rounded-full px-3 text-label-lg text-primary hover:bg-primary/8">
                <Download aria-hidden="true" className="h-4 w-4" /> CSV
              </a>
            </div>
          </div>
          {list.length === 0 && <p className="text-body-md text-on-surface-variant">Niciun {platform.one} nu se potrivește.</p>}
          {statuses.map((s) => {
            const ps = list.filter((p) => p.status === s);
            return ps.length ? (
              <section key={s} aria-label={s}>
                <h3 className="mb-2 text-title-sm text-on-surface first-letter:uppercase">{s}</h3>
                <ul role="list" className="space-y-2">
                  {ps.map((p) => <ProspectRow key={p.channel_id} p={p} statuses={statuses} onMove={onMove} onNote={onNote} onOpen={onOpen} />)}
                </ul>
              </section>
            ) : null;
          })}
        </>
      )}
      <p className="text-body-sm text-on-surface-variant">
        {v?.precision != null
          ? `Precizia Talent Scouting: ${pct(v.precision, 0)} din ${v.decided} recomandări „Semnează”/„Propune” decise au mers mai departe.`
          : 'Precizia Talent Scouting apare după primele decizii ale agenților pe recomandări.'}
      </p>
    </div>
  );
}

function ProspectRow({ p, statuses, onMove, onNote, onOpen }) {
  const platform = usePlatform();
  const [text, setText] = useState('');
  const r = p.last_read || {};
  const name = p.name || p.channel_id;
  const save = async (e) => {
    e.preventDefault();
    if (text.trim() && (await onNote(p, text.trim()))) setText('');
  };
  return (
    <li className="rounded-2xl border border-outline-variant/70 p-3">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <div className="flex min-w-0 flex-1 basis-56 items-center gap-3">
          <Avatar src={p.avatar} className="h-10 w-10" />
          <div className="min-w-0">
            <button type="button" onClick={() => onOpen(p)} className="block max-w-full truncate text-left text-title-sm text-on-surface hover:text-primary hover:underline">{name}</button>
            <p className="truncate text-body-sm text-on-surface-variant">{p.handle}</p>
          </div>
        </div>
        {r.subs != null && (
          <dl className="flex gap-4 text-body-sm">
            {[[platform.subs, compact(r.subs)], r.interactions_median != null ? ['Int. tipice', compact(r.interactions_median)] : ['Viz. tipice', compact(r.views_median)], ['Trend', <Trend key="t" ratio={r.growth} />], [`Ultima ${platform.upload}`, daysAgo(r.last_upload_days)]].map(([k, v]) => (
              <div key={k}><dt className="text-label-sm text-on-surface-variant">{k}</dt><dd className="text-on-surface">{v}</dd></div>
            ))}
          </dl>
        )}
        <div className="flex items-center gap-2">
          <span data-tooltip={p.radar?.recommendation ? `La adăugare: ${p.radar.recommendation.reason}` : undefined}><Decision rec={p.radar?.recommendation} /></span>
          <label>
            <span className="sr-only">Status pentru {name}</span>
            <select value={p.status} onChange={(e) => onMove(p, e.target.value)} className="h-8 rounded-full border border-outline bg-transparent px-2.5 text-label-md text-on-surface">
              {statuses.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
        </div>
      </div>
      {p.notes.length > 0 && (
        <ul role="list" className="mt-2 space-y-0.5 text-body-sm text-on-surface">
          {p.notes.slice(-3).map((n) => <li key={n.at}><span className="text-on-surface-variant">{dateTime(n.at)}</span> {n.text}</li>)}
        </ul>
      )}
      <form className="mt-2 flex gap-1" onSubmit={save}>
        <label className="min-w-0 flex-1">
          <span className="sr-only">Notă pentru {name}</span>
          <input value={text} onChange={(e) => setText(e.target.value)} maxLength={2000} placeholder="Adaugă o notă…"
            className="h-8 w-full rounded-lg border border-transparent bg-surface-container-low px-3 text-body-sm text-on-surface focus:border-primary" />
        </label>
        {text.trim() && <Button size="sm" variant="text" type="submit">Salvează</Button>}
      </form>
    </li>
  );
}
