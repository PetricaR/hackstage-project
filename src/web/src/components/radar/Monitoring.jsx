import React, { useEffect, useState } from 'react';
import { BellRing, RefreshCw, ShieldAlert } from 'lucide-react';
import { fetchRadarChanges, fetchRosterAudit, runRadarWeekly } from '../../lib/api.js';
import { Button, EmptyState } from '../ui.jsx';
import { dateTime } from './format.js';
import { Avatar, CheckIcon, Chip, ErrorLine, Notice, Stat, useAsync } from './parts.jsx';

export function Changes({ onOpen, onRescanned }) {
  const [changes, setChanges] = useState(null);
  const [state, run] = useAsync();
  useEffect(() => {
    fetchRadarChanges().then((r) => setChanges(r.changes)).catch(() => setChanges([]));
  }, []);
  const rescan = async () => {
    const res = await run(() => runRadarWeekly());
    if (!res) return;
    setChanges((await fetchRadarChanges()).changes);
    onRescanned?.();
  };
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <p className="min-w-0 flex-1 basis-64 text-body-md text-on-surface-variant">Ce e nou la canalele din pipeline: creșteri, pauze, agenții noi, reclame nemarcate. Istoricul ține 30 de zile.</p>
        <Button variant="tonal" icon={RefreshCw} onClick={rescan} disabled={state.busy}>{state.busy ? 'Recitesc…' : 'Verifică acum'}</Button>
      </div>
      <ErrorLine error={state.error} />
      {changes && changes.length === 0 && <EmptyState icon={BellRing} title="Nimic nou">Aici apar schimbările după fiecare verificare a canalelor din pipeline.</EmptyState>}
      <ul role="list" className="space-y-1.5">
        {(changes || []).map((c, i) => (
          <li key={`${c.channel_id}-${c.kind}-${i}`} className="flex items-start gap-2 rounded-xl bg-surface-container-low px-3 py-2 text-body-md">
            <span className="shrink-0 rounded-md bg-surface-container-high px-1.5 text-label-md text-on-surface">{c.kind}</span>
            <span className="min-w-0 flex-1 text-on-surface">
              <button type="button" onClick={() => onOpen(c)} className="font-medium hover:text-primary hover:underline">{c.name || c.channel_id}</button>: {c.label}
            </span>
            <span className="shrink-0 text-label-sm text-on-surface-variant">{dateTime(c.at)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

const LEVELS = [['red', 'Mai multe nemarcate'], ['yellow', 'Una nemarcată'], ['green', 'Toate marcate']];

export function RosterAudit({ onAsk, onOpen }) {
  const [data, setData] = useState(null);
  const [only, setOnly] = useState('');
  const [state, run] = useAsync();
  const load = async () => {
    const res = await run(() => fetchRosterAudit());
    if (res) setData(res);
  };
  const withCollabs = data?.talents.filter((t) => t.disclosure.commercial > 0) || [];
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <p className="min-w-0 flex-1 basis-64 text-body-md text-on-surface-variant">Au talentele noastre colaborări nemarcate pe YouTube? (ANPC: #publicitate, #ad, „produs oferit de”)</p>
        <Button variant="tonal" icon={ShieldAlert} onClick={load} disabled={state.busy}>{state.busy ? 'Verific rosterul…' : data ? 'Verifică din nou' : 'Verifică rosterul'}</Button>
      </div>
      <Notice>Uz intern. „Posibil nemarcat”: API-ul public nu arată eticheta YouTube „Include promovare plătită”, deci deschide videoclipul înainte de a concluziona.</Notice>
      <ErrorLine error={state.error} />
      {data && (
        <>
          <dl className="grid grid-cols-[repeat(auto-fit,minmax(8rem,1fr))] gap-4 px-1 py-2">
            <Stat label="Canale verificate" value={data.n_channels} />
            <Stat label="Cu colaborări" value={data.with_collabs} />
            <Stat label="Colaborări" value={data.collab_videos} />
            <Stat label="Posibil nemarcate" value={data.unmarked} />
          </dl>
          <div className="flex flex-wrap gap-1.5">
            {LEVELS.map(([id, label]) => {
              const n = withCollabs.filter((t) => t.disclosure.status === id).length;
              return n ? <Chip key={id} selected={only === id} onClick={() => setOnly(only === id ? '' : id)}>{label} <span className="opacity-70">{n}</span></Chip> : null;
            })}
          </div>
          <ul role="list" className="space-y-2">
            {withCollabs.filter((t) => !only || t.disclosure.status === only).map((t) => (
              <li key={t.channel_id} className="flex gap-3 rounded-2xl border border-outline-variant/70 p-3">
                <Avatar src={t.avatar} className="h-10 w-10" />
                <div className="min-w-0 flex-1">
                  <button type="button" onClick={() => onOpen(t)} className="text-title-sm text-on-surface hover:text-primary hover:underline">{t.name}</button>
                  <p className="flex items-start gap-1.5 text-body-sm text-on-surface"><CheckIcon status={t.disclosure.status} />{t.disclosure.label}</p>
                  {t.disclosure.evidence.length > 0 && <ul className="mt-1 list-disc pl-4 text-body-sm text-on-surface-variant">{t.disclosure.evidence.map((e) => <li key={e}>{e}</li>)}</ul>}
                  {t.disclosure.unmarked > 0 && (
                    <div className="mt-1 flex gap-4 text-label-md text-primary">
                      <button type="button" className="hover:underline" onClick={() => onOpen(t)}>Vezi videoclipurile</button>
                      <button type="button" className="hover:underline" onClick={() => onAsk?.(`Pregătește un mesaj scurt pentru ${t.name} despre marcarea colaborărilor pe YouTube (ANPC): `)}>Pregătește un mesaj pentru talent</button>
                    </div>
                  )}
                </div>
              </li>
            ))}
          </ul>
          <p className="text-label-sm text-on-surface-variant">Verificat la {dateTime(data.read_at)}. {data.disclaimer}</p>
        </>
      )}
    </div>
  );
}
