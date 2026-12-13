import React from 'react';
import { Download, ExternalLink, FileSpreadsheet, FileText, FolderOpen } from 'lucide-react';
import { fetchAgentInfo } from '../lib/api.js';
import { hostLabel } from '../lib/format.js';
import { cx } from './ui.jsx';

function describe(artifact) {
  const url = (artifact.url || '').toLowerCase();
  if (artifact.kind === 'pdf' || /\.pdf(\?|$)/.test(url)) {
    return { icon: FileText, type: 'Raport PDF', tone: 'bg-error-container text-on-error-container', download: true };
  }
  if (artifact.kind === 'docx' || /\.docx?(\?|$)/.test(url)) {
    return { icon: FileText, type: 'Document Word', tone: 'bg-primary-container text-on-primary-container', download: true };
  }
  if (artifact.kind === 'drive' || url.includes('drive.google.com') || url.includes('docs.google.com')) {
    return { icon: FolderOpen, type: 'Google Drive', tone: 'bg-success-container text-on-success-container', download: false };
  }
  return {
    icon: FileSpreadsheet,
    type: artifact.kind === 'report' ? 'Raport' : hostLabel(artifact.url) || 'Fișier',
    tone: 'bg-surface-container-highest text-on-surface-variant',
    download: true,
  };
}

/** A deck (DeckSpec JSON from export_report): the same card, with PowerPoint and Google Slides actions. */
function DeckArtifactCard({ artifact }) {
  const [busy, setBusy] = React.useState(null);
  const [msg, setMsg] = React.useState(null);
  // Google's consent popup must open within the click, so the deck, the export code and Google's script
  // are loaded when the card appears, not after the click.
  const ready = React.useRef({});
  React.useEffect(() => {
    let alive = true;
    fetch(artifact.url)
      .then((r) => (r.ok ? r.json() : null))
      .then((deck) => alive && (ready.current.deck = deck))
      .catch(() => undefined);
    import('../deck-export/googleSlides.ts')
      .then((m) => {
        if (!alive) return;
        ready.current.slides = m;
        m.preloadGoogleAuth();
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [artifact.url]);
  const loadDeck = async () => {
    if (ready.current.deck) return ready.current.deck;
    const res = await fetch(artifact.url);
    if (!res.ok) throw new Error('Prezentarea nu mai este disponibilă.');
    return res.json();
  };
  const pptx = async () => {
    setBusy('pptx');
    setMsg(null);
    try {
      const [{ deckToPptxBlob }, deck] = await Promise.all([import('../deck-export/pptx.ts'), loadDeck()]);
      const blob = await deckToPptxBlob(deck);
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${(deck.title || 'raport').replace(/[^\p{L}\p{N}]+/gu, '-').toLowerCase()}.pptx`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
    } catch (e) {
      setMsg(e.message || 'Exportul PowerPoint a eșuat.');
    } finally {
      setBusy(null);
    }
  };
  const slides = async () => {
    setBusy('slides');
    setMsg(null);
    try {
      const { deck, slides: mod } = ready.current;
      if (!deck || !mod) throw new Error('Prezentarea se încarcă încă. Încearcă din nou peste o clipă.');
      // Decks saved before GOOGLE_CLIENT_ID was set carry null: ask the server for the current one.
      const clientId = artifact.google_client_id
        || (await fetchAgentInfo().then((i) => i.google_client_id, () => null));
      const made = await mod.openDeckInGoogleSlides(deck, clientId || undefined);
      if (made.webViewLink) window.open(made.webViewLink, '_blank', 'noopener');
      setMsg(made.note || 'Prezentarea a fost creată în Google Slides.');
    } catch (e) {
      setMsg(
        e.code === 'not-configured'
          ? 'Google Slides nu e configurat: lipsește GOOGLE_CLIENT_ID. Descarcă PowerPoint; Google Slides îl deschide și el.'
          : e.message || 'Exportul în Google Slides a eșuat.',
      );
    } finally {
      setBusy(null);
    }
  };
  return (
    <div className="flex flex-col gap-2 rounded-2xl border border-outline-variant/80 bg-surface p-3.5">
      <div className="flex items-center gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary-container text-on-primary-container">
          <FileText aria-hidden="true" className="h-5 w-5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-title-sm text-on-surface">{artifact.title || 'Prezentare'}</span>
          <span className="block truncate text-body-sm text-on-surface-variant">Prezentare · PowerPoint sau Google Slides</span>
        </span>
      </div>
      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={pptx} disabled={!!busy}
          className="rounded-full border border-outline-variant px-3 py-1.5 text-label-lg text-primary hover:bg-primary/8 disabled:opacity-50">
          {busy === 'pptx' ? 'Se generează…' : 'Descarcă PowerPoint'}
        </button>
        <button type="button" onClick={slides} disabled={!!busy}
          className="rounded-full border border-outline-variant px-3 py-1.5 text-label-lg text-primary hover:bg-primary/8 disabled:opacity-50">
          {busy === 'slides' ? 'Se creează…' : 'Deschide în Google Slides'}
        </button>
      </div>
      {msg && <p role="status" className="text-body-sm text-on-surface-variant">{msg}</p>}
    </div>
  );
}

export function ArtifactCard({ artifact }) {
  if (artifact.kind === 'deck') return <DeckArtifactCard artifact={artifact} />;
  const meta = describe(artifact);
  const Icon = meta.icon;
  const ActionIcon = meta.download ? Download : ExternalLink;
  const title = artifact.title || 'Document generat';
  const body = (
    <>
      <span className={cx('flex h-10 w-10 shrink-0 items-center justify-center rounded-xl', meta.tone)}>
        <Icon aria-hidden="true" className="h-5 w-5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-title-sm text-on-surface">{title}</span>
        <span className="block truncate text-body-sm text-on-surface-variant">
          {artifact.url ? meta.type : `${meta.type} · link indisponibil`}
        </span>
      </span>
      {artifact.url && (
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-on-surface-variant transition-colors group-hover:bg-on-surface/8 group-hover:text-primary">
          <ActionIcon aria-hidden="true" className="h-[18px] w-[18px]" />
        </span>
      )}
    </>
  );

  const className =
    'group flex items-center gap-3 rounded-2xl border border-outline-variant/80 bg-surface p-3.5 transition-all duration-200 ease-standard';

  if (!artifact.url) return <div className={cx(className, 'opacity-70')}>{body}</div>;

  return (
    <a
      href={artifact.url}
      target="_blank"
      rel="noopener noreferrer"
      className={cx(className, 'hover:-translate-y-0.5 hover:border-primary/40 hover:bg-surface-container-low hover:shadow-elevation-1')}
    >
      {body}
      <span className="sr-only">({meta.download ? 'deschide sau descarcă' : 'deschide'} într-o filă nouă)</span>
    </a>
  );
}
