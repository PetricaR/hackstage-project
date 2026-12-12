import React, { forwardRef, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { ArrowUp, FileText, Image as ImageIcon, Mic, Paperclip, Share2, Square, X } from 'lucide-react';
import { formatBytes } from '../lib/format.js';
import { IconButton, Spinner, cx } from './ui.jsx';

export const ACCEPTED_FILES = '.pdf,.docx,.doc,.png,.jpg,.jpeg,.webp,.heic,.csv,.txt,.md,.json';

const supportsFieldSizing =
  typeof CSS !== 'undefined' && typeof CSS.supports === 'function' && CSS.supports('field-sizing', 'content');

const getSpeechRecognition = () =>
  typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : undefined;

function AttachmentChip({ att, onRemove }) {
  const Icon = (att.mime_type || '').startsWith('image/') ? ImageIcon : FileText;
  return (
    <li className="inline-flex h-8 max-w-[15rem] items-center gap-1.5 rounded-xl border border-outline-variant/80 bg-surface pl-2.5 pr-1 text-label-md text-on-surface shadow-sm">
      <Icon aria-hidden="true" className="h-4 w-4 shrink-0 text-primary" />
      <span className="truncate">{att.name}</span>
      {att.size ? <span className="shrink-0 text-on-surface-variant">{formatBytes(att.size)}</span> : null}
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Elimină ${att.name}`}
        data-tooltip={`Elimină ${att.name}`}
        className="flex h-6 w-6 shrink-0 items-center justify-center rounded-lg text-on-surface-variant hover:bg-on-surface/8"
      >
        <X aria-hidden="true" className="h-3.5 w-3.5" />
      </button>
    </li>
  );
}

export const Composer = forwardRef(function Composer(
  {
    value,
    onChange,
    attachments,
    onAddFiles,
    onRemoveAttachment,
    onSend,
    onStop,
    isStreaming,
    busyElsewhere,
    readingFiles = 0,
    onNotify,
    rootRef,
    selection, // { id, label } of the entity selected in the graph
    onClearSelection,
  },
  textareaRef
) {
  const fileInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const valueRef = useRef(value);
  const localRef = useRef(null);
  const [recording, setRecording] = useState(false);
  const [dragging, setDragging] = useState(false);
  const inputId = useId();
  const SpeechRecognition = getSpeechRecognition();

  valueRef.current = value;

  const setRefs = (el) => {
    localRef.current = el;
    if (typeof textareaRef === 'function') textareaRef(el);
    else if (textareaRef) textareaRef.current = el;
  };

  // Fallback auto-grow where `field-sizing: content` is unsupported.
  useLayoutEffect(() => {
    const el = localRef.current;
    if (!el || supportsFieldSizing) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [value]);

  useEffect(() => () => recognitionRef.current?.abort?.(), []);

  const canSend =
    !busyElsewhere && !isStreaming && readingFiles === 0 && (value.trim().length > 0 || attachments.length > 0);

  const handleKeyDown = (e) => {
    if (e.key !== 'Enter' || e.shiftKey) return;
    // On touch keyboards Enter inserts a newline; the send button submits.
    if (window.matchMedia?.('(pointer: coarse)').matches && !e.metaKey && !e.ctrlKey) return;
    e.preventDefault();
    // Never submit while an IME composition is in progress (keyCode 229
    // catches Safari delivering compositionend before the confirming Enter).
    if (e.nativeEvent.isComposing || e.keyCode === 229) return;
    e.currentTarget.form?.requestSubmit();
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (canSend) onSend();
  };

  const toggleDictation = () => {
    if (!SpeechRecognition) return;
    if (recording) {
      recognitionRef.current?.stop();
      return;
    }
    const rec = new SpeechRecognition();
    rec.lang = 'ro-RO';
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.continuous = false;
    rec.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((r) => r[0]?.transcript || '')
        .join(' ')
        .trim();
      if (!transcript) return;
      const current = valueRef.current;
      onChange(current && !/\s$/.test(current) ? `${current} ${transcript}` : `${current}${transcript}`);
    };
    rec.onerror = (event) => {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        onNotify?.('Permite accesul la microfon pentru dictare vocală.');
      } else if (event.error !== 'aborted' && event.error !== 'no-speech') {
        onNotify?.('Dictarea vocală s-a oprit din cauza unei erori.');
      }
    };
    rec.onend = () => {
      setRecording(false);
      recognitionRef.current = null;
      localRef.current?.focus();
    };
    recognitionRef.current = rec;
    try {
      rec.start();
      setRecording(true);
    } catch {
      recognitionRef.current = null;
    }
  };

  const handlePaste = (e) => {
    const files = Array.from(e.clipboardData?.files || []);
    if (files.length) {
      e.preventDefault();
      onAddFiles(files);
    }
  };

  const dragProps = {
    onDragEnter: (e) => {
      if (Array.from(e.dataTransfer?.types || []).includes('Files')) {
        e.preventDefault();
        setDragging(true);
      }
    },
    onDragOver: (e) => {
      if (Array.from(e.dataTransfer?.types || []).includes('Files')) e.preventDefault();
    },
    onDragLeave: (e) => {
      if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false);
    },
    onDrop: (e) => {
      const files = Array.from(e.dataTransfer?.files || []);
      setDragging(false);
      if (files.length) {
        e.preventDefault();
        onAddFiles(files);
      }
    },
  };

  const placeholder = busyElsewhere
    ? 'Agentul încă lucrează în altă conversație…'
    : recording
      ? 'Te ascult…'
      : selection
        ? `Întreabă despre ${selection.label}…`
        : 'Scrie un mesaj…';

  return (
    <div ref={rootRef} className="shrink-0 bg-surface px-4 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2">
      <form aria-label="Compune mesajul" onSubmit={handleSubmit}>
        <div
          {...dragProps}
          className={cx(
            'relative rounded-3xl border border-outline-variant/75 bg-surface-container-low p-1.5 transition-[background-color,border-color,box-shadow] duration-200 ease-standard focus-within:border-primary/45 focus-within:bg-surface-container focus-within:shadow-elevation-1',
            'has-[textarea:focus-visible]:outline has-[textarea:focus-visible]:outline-2 has-[textarea:focus-visible]:outline-primary/40',
            dragging && 'outline-dashed outline-2 outline-primary'
          )}
        >
          {dragging && (
            <div className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center rounded-3xl bg-primary-container/90 text-title-sm text-on-primary-container">
              Plasează fișierele aici
            </div>
          )}

          {selection && (
            <div className="flex px-0.5 pb-1">
              <span className="inline-flex h-7 min-w-0 items-center gap-1.5 rounded-full bg-secondary-container pl-2.5 pr-1 text-label-md text-on-secondary-container">
                <Share2 aria-hidden="true" className="h-4 w-4 shrink-0" />
                <span className="truncate">Din graf: {selection.label}</span>
                <button
                  type="button"
                  onClick={onClearSelection}
                  aria-label={`Nu mai întreba despre ${selection.label}`}
                  data-tooltip="Scoate din mesaj"
                  className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full hover:bg-on-secondary-container/10"
                >
                  <X aria-hidden="true" className="h-3.5 w-3.5" />
                </button>
              </span>
            </div>
          )}

          {(attachments.length > 0 || readingFiles > 0) && (
            <ul role="list" className="flex flex-wrap gap-1.5 px-2 pb-1 pt-1" aria-label="Fișiere atașate">
              {attachments.map((att, idx) => (
                <AttachmentChip key={`${att.name}-${idx}`} att={att} onRemove={() => onRemoveAttachment(idx)} />
              ))}
              {readingFiles > 0 && (
                <li className="inline-flex h-8 items-center gap-1.5 rounded-xl border border-dashed border-outline-variant px-2.5 text-label-md text-on-surface-variant">
                  <Spinner className="h-3.5 w-3.5 text-primary" />
                  {readingFiles === 1 ? 'Se citește fișierul…' : `Se citesc ${readingFiles} fișiere…`}
                </li>
              )}
            </ul>
          )}

          <div className="flex items-end gap-0.5 [&>button]:my-2 [@media(pointer:coarse)]:[&>button]:my-1">
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept={ACCEPTED_FILES}
              className="hidden"
              tabIndex={-1}
              onChange={(e) => {
                if (e.target.files?.length) onAddFiles(Array.from(e.target.files));
                e.target.value = '';
              }}
            />
            <IconButton
              size="sm"
              icon={Paperclip}
              label="Atașează fișiere (PDF, Word, imagini, CSV)"
              onClick={() => fileInputRef.current?.click()}
            />
          <label htmlFor={inputId} className="sr-only">
            Mesaj către agent
          </label>
          <textarea
            ref={setRefs}
            id={inputId}
            rows={1}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={handleKeyDown}
            onPaste={handlePaste}
            placeholder={placeholder}
            enterKeyHint="send"
            className="scroll-thin block max-h-[10rem] min-h-12 min-w-0 flex-1 resize-none overflow-y-auto bg-transparent px-1 py-3.5 text-body-md [@media(pointer:coarse)]:py-[0.6875rem] [@media(pointer:coarse)]:text-body-lg text-on-surface placeholder:whitespace-nowrap placeholder:text-on-surface-variant focus:outline-none [field-sizing:content]"
          />
            {SpeechRecognition && (
              <IconButton
                size="sm"
                icon={recording ? Square : Mic}
                label={recording ? 'Oprește dictarea' : 'Dictează în română'}
                variant={recording ? 'selected' : 'standard'}
                aria-pressed={recording}
                className={recording ? 'motion-safe:animate-pulse' : undefined}
                onClick={toggleDictation}
              />
            )}
            {isStreaming ? (
              <IconButton
                size="sm"
                icon={Square}
                label="Oprește răspunsul"
                variant="inverse"
                iconClassName="h-3.5 w-3.5 fill-current"
                onClick={onStop}
              />
            ) : (
              <IconButton type="submit" size="sm" icon={ArrowUp} label="Trimite" variant="filled" softDisabled={!canSend} />
            )}
          </div>
        </div>
        <p className="mt-1.5 truncate text-center text-label-sm font-normal text-on-surface-variant">
          Agentul poate greși. Verifică datele importante.
        </p>
      </form>
    </div>
  );
});
