import React, { memo, useEffect, useMemo, useRef, useState } from 'react';
import { Check, CircleAlert, Copy, Globe, Paperclip, RotateCcw, Share2, Volume2, VolumeX } from 'lucide-react';
import { MarkdownContent } from '../lib/markdown.jsx';
import { normalizeSymbols } from '../lib/symbols.js';
import { mergeArtifacts, mergeListings } from '../lib/events.js';
import { formatDuration, hostLabel } from '../lib/format.js';
import { PropertyCard } from './PropertyCard.jsx';
import { ArtifactCard } from './ArtifactCard.jsx';
import { AgentActivity } from './ToolTimeline.jsx';
import { AiMark, Button, IconButton } from './ui.jsx';

const INLINE_LISTINGS = 6;

function speakableText(markdown) {
  return normalizeSymbols(markdown || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/https?:\/\/\S+/g, 'link')
    .replace(/[#*_`>|~]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 4000);
}

function useCopy() {
  const [copied, setCopied] = useState(false);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);
  const copy = async (text) => {
    try {
      await navigator.clipboard.writeText(text || '');
      setCopied(true);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), 1800);
    } catch {
      // clipboard unavailable (insecure context or permission denied)
    }
  };
  return [copied, copy];
}

function UserMessage({ msg }) {
  const [copied, copy] = useCopy();
  const attachments = msg.attachments || [];
  return (
    <div className="animate-rise-in group flex flex-col items-end gap-1.5">
      {attachments.length > 0 && (
        <ul role="list" className="flex max-w-[85%] flex-wrap justify-end gap-1.5" aria-label="Fișiere atașate">
          {attachments.map((att, idx) => (
            <li
              key={`${att.name}-${idx}`}
              className="inline-flex h-8 max-w-[16rem] items-center gap-1.5 rounded-lg border border-outline-variant px-2.5 text-label-md text-on-surface-variant"
            >
              <Paperclip aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">{att.name}</span>
            </li>
          ))}
        </ul>
      )}
      {msg.graph_selection && (
        <p className="flex max-w-[85%] items-center gap-1.5 text-body-sm text-on-surface-variant">
          <Share2 aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
          <span className="truncate">Din graf: {msg.graph_selection.label}</span>
        </p>
      )}
      {msg.text && (
        <div className="max-w-[85%] whitespace-pre-wrap break-words rounded-3xl rounded-tr-md border border-outline-variant/40 bg-surface-container-high px-4 py-2.5 text-body-md text-on-surface shadow-sm">
          {msg.text}
        </div>
      )}
      {msg.text && (
        <div className="opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100 [@media(hover:none)]:opacity-100">
          <IconButton size="sm" icon={copied ? Check : Copy} label={copied ? 'Copiat' : 'Copiază mesajul'} onClick={() => copy(msg.text)} />
        </div>
      )}
    </div>
  );
}

function Section({ title, children }) {
  return (
    <section className="space-y-2 pt-1">
      <h3 className="text-title-sm text-on-surface">{title}</h3>
      {children}
    </section>
  );
}

function AgentMessage({ msg, onAppraise, onRetry }) {
  const [copied, copy] = useCopy();
  const [showAll, setShowAll] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const speakingRef = useRef(false);

  useEffect(
    () => () => {
      if (speakingRef.current && 'speechSynthesis' in window) window.speechSynthesis.cancel();
    },
    []
  );

  // The same listing can come back from several tools in one turn.
  const listings = useMemo(() => mergeListings([], msg.listings || []), [msg.listings]);
  const artifacts = useMemo(() => mergeArtifacts([], msg.artifacts || []), [msg.artifacts]);
  const citations = msg.citations || [];
  const hasActivity = Boolean(msg.thoughts) || (msg.tool_calls || []).length > 0;
  const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window;

  const toggleSpeak = () => {
    if (!canSpeak) return;
    const synth = window.speechSynthesis;
    synth.cancel();
    if (speaking) {
      speakingRef.current = false;
      setSpeaking(false);
      return;
    }
    const utter = new SpeechSynthesisUtterance(speakableText(msg.text));
    utter.lang = 'ro-RO';
    utter.onend = utter.onerror = () => {
      speakingRef.current = false;
      setSpeaking(false);
    };
    speakingRef.current = true;
    setSpeaking(true);
    synth.speak(utter);
  };

  return (
    <div className="animate-rise-in flex gap-2.5">
      <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-surface-container-low ring-1 ring-outline-variant/60">
        <AiMark className="h-4 w-4" animated={msg.streaming} />
      </div>

      <div className="min-w-0 flex-1 space-y-3 pt-0.5">
        <AgentActivity
          thoughts={msg.thoughts}
          toolCalls={msg.tool_calls}
          streaming={msg.streaming}
          hasText={Boolean(msg.text)}
          durationMs={msg.duration_ms}
        />

        {msg.streaming && !msg.text && !hasActivity && <p className="shimmer-text text-body-md">Se gândește…</p>}

        {msg.text && (
          <div className="md-panel">
            <MarkdownContent text={msg.text} />
          </div>
        )}

        {msg.error && (
          <div role="alert" className="flex items-start gap-3 rounded-2xl bg-error-container p-4 text-on-error-container">
            <CircleAlert aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
            <div className="min-w-0 flex-1">
              <p className="text-title-sm">Răspunsul nu a putut fi finalizat</p>
              <p className="mt-0.5 break-words text-body-md">{msg.error}</p>
            </div>
            {onRetry && (
              <Button variant="text" size="sm" icon={RotateCcw} onClick={() => onRetry(msg.id)} className="!text-on-error-container hover:!bg-on-error-container/8">
                Reîncearcă
              </Button>
            )}
          </div>
        )}

        {msg.stopped && !msg.error && <p className="text-body-md italic text-on-surface-variant">Ai oprit răspunsul.</p>}

        {artifacts.length > 0 && (
          <Section title={artifacts.length === 1 ? 'Document generat' : `Documente generate (${artifacts.length})`}>
            <div className="grid grid-cols-1 gap-2">
              {artifacts.map((art, idx) => (
                <ArtifactCard key={art.url || idx} artifact={art} />
              ))}
            </div>
          </Section>
        )}

        {listings.length > 0 && (
          <Section title={`Proprietăți găsite (${listings.length})`}>
            <div className="grid grid-cols-1 gap-2">
              {(showAll ? listings : listings.slice(0, INLINE_LISTINGS)).map((item, idx) => (
                <PropertyCard key={item.id || item.url || idx} item={item} onAppraise={onAppraise} />
              ))}
            </div>
            {!showAll && listings.length > INLINE_LISTINGS && (
              <Button variant="outlined" size="sm" onClick={() => setShowAll(true)} className="mt-1">
                Vezi toate cele {listings.length} proprietăți
              </Button>
            )}
          </Section>
        )}

        {citations.length > 0 && (
          <Section title="Surse">
            <ul role="list" className="flex flex-wrap gap-1.5">
              {citations.map((cit, idx) => (
                <li key={cit.url || idx}>
                  <a
                    href={cit.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    data-tooltip={cit.title || cit.url}
                    className="inline-flex h-8 max-w-[16rem] items-center gap-1.5 rounded-lg border border-outline-variant px-2.5 text-label-md text-on-surface-variant transition-colors hover:bg-on-surface/8"
                  >
                    <Globe aria-hidden="true" className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{cit.title || hostLabel(cit.url) || cit.url}</span>
                  </a>
                </li>
              ))}
            </ul>
          </Section>
        )}

        {!msg.streaming && msg.text && (
          <div className="-ml-2 flex items-center gap-0.5 text-on-surface-variant">
            <IconButton
              size="sm"
              icon={copied ? Check : Copy}
              label={copied ? 'Copiat' : 'Copiază răspunsul'}
              onClick={() => copy(normalizeSymbols(msg.text))}
            />
            {canSpeak && (
              <IconButton
                size="sm"
                icon={speaking ? VolumeX : Volume2}
                label={speaking ? 'Oprește redarea' : 'Ascultă răspunsul'}
                variant={speaking ? 'selected' : 'standard'}
                onClick={toggleSpeak}
              />
            )}
            {msg.duration_ms ? (
              <span className="ml-2 text-body-sm tabular-nums text-on-surface-variant">{formatDuration(msg.duration_ms)}</span>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}

export const MessageBubble = memo(function MessageBubble({ msg, onAppraise, onRetry }) {
  if (msg.role === 'user') return <UserMessage msg={msg} />;
  return <AgentMessage msg={msg} onAppraise={onAppraise} onRetry={onRetry} />;
});
