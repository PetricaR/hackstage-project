import React, { useEffect, useRef, useState } from 'react';
import { BookOpen, Download } from 'lucide-react';
import { MarkdownContent } from '../lib/markdown.jsx';
import { dossierMarkdownUrl, fetchDossier } from '../lib/api.js';

/**
 * A campaign's or a brand's dossier: table of contents and chapters, built by the backend from the same facts
 * the chat and the reports use. A link to an entity (`#node=<id>`) shows it on the graph through `onFocusNode`.
 */
export function DossierPanel({ dossier, onFocusNode }) {
  const [state, setState] = useState({ status: 'idle' });
  const bodyRef = useRef(null);
  const kind = dossier?.kind;
  const id = dossier?.id;

  useEffect(() => {
    if (!kind || !id) return undefined;
    const ctrl = new AbortController();
    setState({ status: 'loading' });
    fetchDossier(kind, id, { signal: ctrl.signal })
      .then((data) => setState({ status: 'ready', data }))
      .catch((err) => {
        if (!ctrl.signal.aborted) setState({ status: 'error', error: err?.message || 'Nu am putut încărca dosarul' });
      });
    return () => ctrl.abort();
  }, [kind, id]);

  const onClick = (e) => {
    const a = e.target.closest?.('a[href^="#node="]');
    if (!a) return;
    e.preventDefault();
    onFocusNode?.(decodeURIComponent(a.getAttribute('href').slice('#node='.length)));
  };
  const goTo = (chapter) => {
    bodyRef.current?.querySelector(`#dosar-${chapter}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  if (!kind) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 p-6 text-center text-body-md text-on-surface-variant">
        <BookOpen aria-hidden="true" className="h-8 w-8" />
        <p>Cere agentului dosarul unei campanii sau al unui brand, de exemplu „Deschide dosarul Lidl”.</p>
      </div>
    );
  }
  if (state.status === 'error') {
    return <p role="alert" className="p-6 text-body-md text-error">{state.error}</p>;
  }
  if (state.status !== 'ready') {
    return <p className="p-6 text-body-md text-on-surface-variant" aria-live="polite">Se încarcă dosarul…</p>;
  }

  const d = state.data;
  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="shrink-0 border-b border-outline-variant/60 px-5 py-3">
        <p className="text-label-md uppercase text-on-surface-variant">{d.kind === 'brand' ? 'Dosar brand' : 'Dosar campanie'}</p>
        <h2 className="text-title-lg text-on-surface">{d.title}</h2>
        {d.subtitle && <p className="text-body-sm text-on-surface-variant">{d.subtitle}</p>}
        <div className="mt-2 flex flex-wrap items-center gap-3 text-body-sm">
          <a href={dossierMarkdownUrl(d.kind, d.id)} download className="inline-flex items-center gap-1 text-primary hover:underline">
            <Download aria-hidden="true" className="h-4 w-4" /> Descarcă Markdown
          </a>
          {d.as_of && <span className="text-on-surface-variant">date din {d.as_of}</span>}
        </div>
      </header>
      <div className="flex min-h-0 flex-1">
        <nav aria-label="Cuprins" className="hidden w-44 shrink-0 overflow-y-auto border-r border-outline-variant/60 py-3 lg:block">
          <ol>
            {d.chapters.map((c) => (
              <li key={c.id}>
                <button type="button" onClick={() => goTo(c.id)} className="w-full px-4 py-1.5 text-left text-body-sm text-on-surface-variant hover:text-primary">
                  {c.title}
                </button>
              </li>
            ))}
          </ol>
        </nav>
        <div ref={bodyRef} onClick={onClick} className="min-w-0 flex-1 overflow-y-auto px-5 py-4">
          {d.chapters.map((c) => (
            <section key={c.id} id={`dosar-${c.id}`} aria-labelledby={`dosar-h-${c.id}`} className="mb-6 scroll-mt-2">
              <h3 id={`dosar-h-${c.id}`} className="mb-2 text-title-md text-on-surface">{c.title}</h3>
              <MarkdownContent text={c.markdown} />
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
