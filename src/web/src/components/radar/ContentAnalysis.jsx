import React, { useEffect, useRef, useState } from 'react';
import { ChevronDown, Presentation, RefreshCw, Sparkles } from 'lucide-react';
import { createContentPresentation, fetchContentAnalysis, streamContentAnalysis } from '../../lib/api.js';
import { ArtifactCard } from '../ArtifactCard.jsx';
import { Button, Spinner, cx } from '../ui.jsx';
import { VideoPicker } from './VideoPicker.jsx';
import { compact, dateTime, day, duration, times } from './format.js';
import { ErrorLine, Notice, Segmented, useAsync } from './parts.jsx';

const STEPS = { channel: 'Citesc canalul…', watch: 'Gemini urmărește videoclipurile', synthesis: 'Compar videoclipurile și scriu concluziile…' };
const AUDIENCES = [
  { id: 'echipa', label: 'Echipa', hint: 'Intern: tot ce s-a găsit' },
  { id: 'creator', label: 'Creator', hint: 'Ce îi iese, ce îmbunătățește, ce filmează' },
  { id: 'brand', label: 'Brand', hint: 'Prezintă creatorul, fără critici și fără clipurile slabe' },
];
const watchUrl = (id, s) => `https://www.youtube.com/watch?v=${id}${s ? `&t=${s}s` : ''}`;
const tidy = (title) => title.replace(/\s*#\S+/g, '').trim() || title;

/** Gemini watches a sample of the channel's videos; a presentation is made only when asked for. */
export function ContentAnalysis({ channelId, uploads = [], onNotify }) {
  const [analysis, setAnalysis] = useState(null);
  const [progress, setProgress] = useState(null);
  const [run, start] = useAsync();
  const [manual, setManual] = useState(false);
  const [picked, setPicked] = useState([]);
  const abortRef = useRef(null);
  useEffect(() => {
    let alive = true;
    // A missing saved analysis is not an error worth showing: the button makes one.
    fetchContentAnalysis(channelId).then((r) => alive && setAnalysis((a) => a || r.analysis)).catch(() => undefined);
    return () => {
      alive = false;
      abortRef.current?.abort();
    };
  }, [channelId]);

  const setMode = (mode) => {
    setManual(mode === 'manual');
    // Start from what was watched last time: usually one or two videos are swapped.
    if (mode === 'manual' && !picked.length && analysis) setPicked(analysis.videos.map((v) => v.id).filter((id) => uploads.some((u) => u.id === id)));
  };
  const analyze = async () => {
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setProgress(null);
    const res = await start(() => streamContentAnalysis(channelId, { signal: ctrl.signal, onProgress: setProgress, videos: manual ? picked : undefined }));
    if (!res) return;
    setAnalysis(res);
    onNotify?.(`Analiza conținutului pentru „${res.name}” e gata.`);
  };

  return (
    <section aria-label="Analiza conținutului" className="rounded-2xl border border-outline-variant/70 p-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="min-w-0 flex-1 basis-60">
          <h3 className="text-title-sm text-on-surface">Analiza conținutului</h3>
          <p className="text-body-sm text-on-surface-variant">
            {analysis ? `${analysis.videos.length === 1 ? `Un videoclip ${analysis.chosen ? 'ales de tine, ' : ''}urmărit` : `${analysis.videos.length} videoclipuri ${analysis.chosen ? 'alese de tine, ' : ''}urmărite`} de ${analysis.model} · ${dateTime(analysis.analyzed_at)}`
              : 'Gemini urmărește până la 8 videoclipuri, bune și slabe, și spune ce le deosebește. Durează 1–3 minute.'}
          </p>
        </div>
        {run.busy ? <Button variant="text" size="sm" onClick={() => abortRef.current?.abort()}>Oprește</Button>
          : <Button variant={analysis && !manual ? 'text' : 'filled'} size="sm" icon={analysis && !manual ? RefreshCw : Sparkles} disabled={manual && !picked.length} onClick={analyze}>
              {manual ? (picked.length ? `Analizează ${picked.length} ${picked.length === 1 ? 'videoclip' : 'videoclipuri'}` : 'Alege un videoclip') : analysis ? 'Analizează din nou' : 'Analizează conținutul'}
            </Button>}
      </div>
      {!run.busy && uploads.length > 0 && (
        <div className="mt-3 space-y-3">
          <Segmented label="Ce videoclipuri urmărește Gemini" value={manual ? 'manual' : 'auto'} onChange={setMode}
            options={[{ id: 'auto', label: 'Alese automat' }, { id: 'manual', label: 'Le aleg eu' }]} />
          {manual && <VideoPicker uploads={uploads} value={picked} onChange={setPicked} />}
        </div>
      )}
      {run.busy && (
        <p role="status" className="mt-3 flex items-center gap-2 text-body-md text-on-surface-variant">
          <Spinner className="h-4 w-4 text-primary" />
          {STEPS[progress?.stage || 'channel']}{progress?.stage === 'watch' && ` · ${progress.done} din ${progress.total}`}
        </p>
      )}
      {run.error && <div className="mt-3"><ErrorLine error={run.error} /></div>}
      {analysis && <Findings a={analysis} />}
      {analysis && !run.busy && <Deck key={analysis.analyzed_at} channelId={channelId} />}
    </section>
  );
}

function Findings({ a }) {
  const byId = Object.fromEntries(a.videos.map((v) => [v.id, v]));
  const single = a.videos.length === 1; // nothing to compare: its own reading is the result
  const hasWeak = a.videos.some((v) => v.role === 'weak');
  const { last_upload_days: quiet, last_upload: last } = a.figures || {};
  return (
    <div className="mt-4 space-y-5">
      {quiet > 60 && <Notice>Ultima încărcare e din {day(last)}: analiza descrie conținutul de până atunci.</Notice>}
      <div>
        <p className="text-title-md text-on-surface">{a.headline}</p>
        <p className="mt-1 max-w-[75ch] text-body-md text-on-surface-variant">{a.summary}</p>
      </div>
      <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,24rem),1fr))] gap-x-6 gap-y-5">
        <Claims title="Ce funcționează" items={a.works} byId={byId} note={(c) => hasWeak && !c.sets_apart && 'Apare și la clipurile slabe: e stilul canalului.'} />
        <Claims title="Ce se poate îmbunătăți" items={a.limits} byId={byId} />
        <Claims title="Recomandări" items={a.recommendations} byId={byId} />
        <Claims title="Idei de videoclipuri" items={a.ideas} byId={byId} note={(c) => `${c.format} · primele secunde: ${c.hook}`} />
      </div>
      {a.abcd?.length > 0 && <More label="Criteriile ABCD ale Google"><Abcd rows={a.abcd} /></More>}
      <More label="Temele canalului și potrivirea cu branduri">
        <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,19rem),1fr))] gap-x-6 gap-y-5">
          <Claims title="Temele canalului" items={a.pillars} byId={byId} />
          <Claims title="Branduri care ar intra firesc" items={a.brand_fit} byId={byId} />
        </div>
      </More>
      <More label={single ? 'Videoclipul urmărit' : `Videoclipurile urmărite (${a.videos.length})`} open={single}>
        <ul role="list" className="divide-y divide-outline-variant/60">{a.videos.map((v) => <Watched key={v.id} v={v} />)}</ul>
        {a.failed.length > 0 && <p className="text-body-sm text-on-surface-variant">Nu au putut fi urmărite: {a.failed.map((x) => tidy(x.title)).join('; ')}.</p>}
      </More>
      <p className="text-label-sm text-on-surface-variant">{single ? 'Observații generate automat despre un singur videoclip, nu despre tot canalul.' : 'Eșantion mic, observații generate automat: arată ce diferă, nu dovedesc cauza.'} Cifrele sunt calculate de WBT din date YouTube.</p>
    </div>
  );
}

function Claims({ title, items, byId, note }) {
  if (!items.length) return null;
  return (
    <div>
      <h4 className="mb-2 text-label-lg text-primary">{title}</h4>
      <ul role="list" className="space-y-3">
        {items.map((c) => (
          <li key={c.title} className="text-body-sm text-on-surface-variant">
            <p className="text-label-lg text-on-surface">{c.title}</p>
            <p>{c.text}</p>
            {note?.(c) && <p className="italic">{note(c)}</p>}
            <p className="truncate">
              {c.videos.slice(0, 2).map((id, i) => byId[id] && (
                <React.Fragment key={id}>{i > 0 && ', '}<a href={watchUrl(id)} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline">{tidy(byId[id].title)}</a></React.Fragment>
              ))}
              {c.videos.length > 2 && ` și încă ${c.videos.length - 2}`}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}

const LETTERS = { A: 'Atenție', B: 'Branding', C: 'Conexiune', D: 'Direcție' };
const share = ([met, of]) => (of ? `${met} din ${of}` : '–');

/** Each criterion in the videos above and under what is usual. */
function Abcd({ rows }) {
  const sorted = [...rows].sort((x, y) => x.letter.localeCompare(y.letter)); // stable: the widest gap stays first in its letter
  return (
    <div className="max-w-[48rem] text-body-sm text-on-surface-variant">
      <table className="w-full">
        <caption className="sr-only">Câte videoclipuri îndeplinesc fiecare criteriu ABCD</caption>
        <thead>
          <tr className="border-b border-outline-variant text-left text-label-md">
            <th scope="col" className="py-2 pr-3 font-medium">Criteriu</th>
            <th scope="col" className="py-2 pr-3 font-medium">Peste obișnuit</th>
            <th scope="col" className="py-2 font-medium">Sub obișnuit</th>
          </tr>
        </thead>
        {Object.entries(LETTERS).map(([letter, label]) => {
          const mine = sorted.filter((r) => r.letter === letter);
          return (
            <tbody key={letter}>
              <tr><th scope="rowgroup" colSpan={3} className="pb-1 pt-3 text-left text-label-lg text-primary">{label}{!mine.length && <span className="font-normal text-on-surface-variant"> · nu se aplică: niciun brand promovat în clipurile comparate</span>}</th></tr>
              {mine.map((r) => (
                <tr key={r.key} className="border-b border-outline-variant/50">
                  <th scope="row" className="py-1.5 pr-3 text-left font-normal text-on-surface">{r.label}{Math.abs(r.gap || 0) >= 0.5 && <span className="ml-2 whitespace-nowrap rounded-md bg-primary-container px-1.5 py-0.5 text-label-sm text-on-primary-container">diferență mare</span>}</th>
                  <td className="whitespace-nowrap py-1.5 pr-3 tabular-nums">{share(r.good)}</td>
                  <td className="whitespace-nowrap py-1.5 tabular-nums">{share(r.weak)}</td>
                </tr>
              ))}
            </tbody>
          );
        })}
      </table>
      <p className="mt-2 text-label-sm">ABCD e cadrul Google pentru reclame video; la conținut obișnuit e un ghid, nu o notă. Evaluare WBT cu Gemini, nu un scor oficial Google.</p>
    </div>
  );
}

function VideoAbcd({ id, abcd }) {
  return (
    <details>
      <summary className="cursor-pointer text-on-surface-variant hover:text-on-surface">
        <span className="text-on-surface">ABCD:</span> {abcd.letters.map((x) => `${x.label} ${x.of ? `${x.met}/${x.of}` : 'nu se aplică'}`).join(' · ')}
      </summary>
      <ul role="list" className="mt-1 space-y-1 pl-4">
        {abcd.criteria.map((c) => (
          <li key={c.key}>
            <span className="text-on-surface">{c.met ? 'Da' : c.met === false ? 'Nu' : 'Neverificabil'} · {c.label}</span>
            {c.at && <> <a href={watchUrl(id, c.s)} target="_blank" rel="noopener noreferrer" className="tabular-nums text-primary hover:underline">{c.at}</a></>} {c.evidence}
          </li>
        ))}
      </ul>
    </details>
  );
}

function More({ label, open, children }) {
  return (
    <details open={open} className="group/m">
      <summary className="inline-flex cursor-pointer list-none items-center gap-1 text-label-lg text-primary [&::-webkit-details-marker]:hidden">
        <ChevronDown aria-hidden="true" className="h-4 w-4 transition-transform group-open/m:rotate-180" /> {label}
      </summary>
      <div className="mt-3">{children}</div>
    </details>
  );
}

function Watched({ v }) {
  const r = v.reading;
  const moments = [['Bine făcut', r.strengths], ['De îmbunătățit', r.weaknesses]].filter(([, ms]) => ms.length);
  return (
    <li className="flex gap-3 py-3 text-body-sm text-on-surface-variant">
      <img src={`https://i.ytimg.com/vi/${v.id}/default.jpg`} alt="" loading="lazy" referrerPolicy="no-referrer" className="h-12 w-[5.25rem] shrink-0 rounded-lg bg-surface-container-high object-cover" />
      <div className="min-w-0 flex-1 space-y-1">
        <a href={watchUrl(v.id)} target="_blank" rel="noopener noreferrer" className="line-clamp-1 text-body-md text-on-surface hover:text-primary hover:underline">{tidy(v.title)}</a>
        <p>
          {[v.role_label, v.short ? 'Short' : 'Long-form', day(v.published), `${compact(v.views)} vizualizări`, v.lift == null ? 'prea nou ca să fie comparat' : `${times(v.lift)} față de obișnuit`,
            v.watched_s < v.duration_s && `urmărite primele ${duration(v.watched_s)}`].filter(Boolean).join(' · ')}
        </p>
        <p><span className="text-on-surface">Deschidere ({r.hook_strength}):</span> {r.hook}</p>
        {moments.map(([label, ms]) => (
          <p key={label}>
            <span className="text-on-surface">{label}:</span>{' '}
            {ms.map((m, i) => <React.Fragment key={m.at + m.text}>{i > 0 && ' '}<a href={watchUrl(v.id, m.s)} target="_blank" rel="noopener noreferrer" className="tabular-nums text-primary hover:underline">{m.at}</a> {m.text}</React.Fragment>)}
          </p>
        ))}
        {r.abcd?.brand && <p><span className="text-on-surface">Pare promovat:</span> {r.abcd.brand}</p>}
        {r.abcd && <VideoAbcd id={v.id} abcd={r.abcd} />}
      </div>
    </li>
  );
}

function Deck({ channelId }) {
  const [audience, setAudience] = useState('echipa');
  const [brand, setBrand] = useState('');
  const [made, setMade] = useState(null);
  const [state, run] = useAsync();
  const submit = async (e) => {
    e.preventDefault();
    setMade(null);
    const res = await run(() => createContentPresentation({ channel: channelId, audience, brand: audience === 'brand' ? brand.trim() : '' }));
    if (res) setMade(res);
  };
  return (
    <form onSubmit={submit} aria-label="Prezentare" className="mt-5 space-y-3 rounded-2xl bg-surface-container-low p-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-label-lg text-on-surface">Prezentare pentru</span>
        <Segmented label="Pentru cine e prezentarea" value={audience} options={AUDIENCES} onChange={(x) => { setAudience(x); setMade(null); }} />
        {audience === 'brand' && (
          <label className="min-w-0 basis-40">
            <span className="sr-only">Brandul (opțional)</span>
            <input value={brand} onChange={(e) => setBrand(e.target.value)} maxLength={60} placeholder="Brandul (opțional)" className="h-9 w-full rounded-lg border border-outline-variant bg-transparent px-3 text-body-md text-on-surface focus:border-primary" />
          </label>
        )}
        <Button type="submit" size="sm" variant="filled" icon={Presentation} disabled={state.busy}>{state.busy ? 'Se scrie…' : 'Creează prezentarea'}</Button>
      </div>
      <p className="text-body-sm text-on-surface-variant">{AUDIENCES.find((x) => x.id === audience).hint}. PowerPoint, Google Slides și PDF. Citește textul înainte să trimiți: e generat automat.</p>
      <ErrorLine error={state.error} />
      {made && (
        <div role="status" className="space-y-3">
          {made.warning && <p className="rounded-xl bg-error-container px-3 py-2 text-body-sm text-on-error-container">{made.warning}</p>}
          {!made.written_by_model && <Notice>Gemini nu a răspuns la timp: prezentarea are titluri standard. O poți crea din nou.</Notice>}
          <div className={cx('grid gap-3', 'grid-cols-[repeat(auto-fit,minmax(min(100%,18rem),1fr))]')}>{made.artifacts.map((x) => <ArtifactCard key={x.url} artifact={x} />)}</div>
        </div>
      )}
    </form>
  );
}
