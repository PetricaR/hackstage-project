/**
 * shadcn/ui-style primitives, hand-rolled on Tailwind.
 *
 * Same approach shadcn takes (copy-in components you own, styled with utilities and
 * variant maps) without the CLI's interactive scaffold. Kept in one file because the set
 * is small and used everywhere.
 *
 * Every colour here is a semantic token from `index.css` — `surface`, `line`, `fg`,
 * `primary`, `ok/warn/bad` — never a raw palette shade. That is what lets the theme flip
 * without a single `dark:` variant in the components.
 */

import { Loader2, X } from 'lucide-react'
import type {
  ButtonHTMLAttributes,
  CSSProperties,
  HTMLAttributes,
  InputHTMLAttributes,
  LabelHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from 'react'
import { useEffect, useId, useState } from 'react'
import { cn } from '@/lib/utils'

/* ------------------------------------------------------------------ Button */

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'accent' | 'quiet'
type ButtonSize = 'xs' | 'sm' | 'md' | 'lg' | 'icon'

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    'bg-primary text-white shadow-card hover:bg-primary-hover active:translate-y-px',
  accent: 'bg-accent-500 text-white shadow-card hover:bg-accent-600 active:translate-y-px',
  secondary:
    'bg-surface text-fg ring-1 ring-line-strong/70 shadow-card hover:bg-surface-2 hover:ring-line-strong',
  ghost: 'text-fg-muted hover:bg-surface-3 hover:text-fg',
  quiet: 'bg-surface-3 text-fg hover:bg-line',
  danger: 'bg-bad text-white shadow-card hover:brightness-110',
}

const BUTTON_SIZES: Record<ButtonSize, string> = {
  xs: 'h-7 gap-1.5 px-2.5 text-xs',
  sm: 'h-8.5 gap-1.5 px-3 text-xs',
  md: 'h-10 gap-2 px-4 text-sm',
  lg: 'h-12 gap-2 px-6 text-[15px]',
  icon: 'size-9 gap-0',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
  size?: ButtonSize
  loading?: boolean
}

export function Button({
  className,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-lg font-semibold whitespace-nowrap',
        'transition-[background-color,box-shadow,color,transform] duration-150',
        'disabled:pointer-events-none disabled:opacity-45',
        BUTTON_VARIANTS[variant],
        BUTTON_SIZES[size],
        className,
      )}
      disabled={disabled || loading}
      {...props}
    >
      {loading && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  )
}

/* -------------------------------------------------------------------- Card */

export function Card({
  className,
  raised = false,
  ...props
}: HTMLAttributes<HTMLDivElement> & { raised?: boolean }) {
  return (
    <div
      className={cn(
        'rounded-2xl border border-line bg-surface',
        raised ? 'shadow-raised' : 'shadow-card',
        className,
      )}
      {...props}
    />
  )
}

export function CardHeader({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('border-b border-line px-5 py-4', className)} {...props} />
}

export function CardTitle({ className, ...props }: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h2
      className={cn('font-display text-[15px] leading-tight font-bold text-fg', className)}
      {...props}
    />
  )
}

export function CardDescription({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return <p className={cn('mt-1 text-sm leading-relaxed text-fg-muted', className)} {...props} />
}

export function CardContent({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('px-5 py-4', className)} {...props} />
}

export function CardFooter({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        'flex items-center gap-3 border-t border-line bg-surface-2/60 px-5 py-3.5',
        className,
      )}
      {...props}
    />
  )
}

/** Small all-caps rule used to open a section inside a card. */
export function SectionLabel({ className, ...props }: HTMLAttributes<HTMLParagraphElement>) {
  return (
    <p
      className={cn(
        'text-[11px] font-bold tracking-[0.09em] text-fg-subtle uppercase',
        className,
      )}
      {...props}
    />
  )
}

/* ------------------------------------------------------------ Input / Text */

const FIELD_BASE =
  'w-full rounded-lg border border-line bg-surface text-fg shadow-inset ' +
  'placeholder:text-fg-subtle transition-[border-color,box-shadow] ' +
  'focus:border-primary focus:ring-2 focus:ring-primary/20 focus:outline-none ' +
  'disabled:bg-surface-2 disabled:text-fg-subtle'

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(FIELD_BASE, 'h-10 px-3 text-sm', className)} {...props} />
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(FIELD_BASE, 'px-3.5 py-2.5 text-sm leading-relaxed', className)}
      {...props}
    />
  )
}

/** Native select, themed — one control height everywhere instead of three. */
export function Select({ className, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        FIELD_BASE,
        'h-10 appearance-none bg-[length:16px] bg-[right_0.65rem_center] bg-no-repeat pr-9 pl-3 text-sm font-medium',
        className,
      )}
      style={{
        backgroundImage:
          "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%238794a8' stroke-width='2.5' stroke-linecap='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E\")",
      }}
      {...props}
    />
  )
}

export function Label({ className, ...props }: LabelHTMLAttributes<HTMLLabelElement>) {
  return (
    <label
      className={cn(
        'mb-1.5 block text-[11px] font-bold tracking-[0.06em] text-fg-subtle uppercase',
        className,
      )}
      {...props}
    />
  )
}

/** ⌘↵-style key hint. */
export function Kbd({ children }: { children: ReactNode }) {
  return (
    <kbd className="rounded border border-line bg-surface-2 px-1.5 py-0.5 font-sans text-[11px] font-semibold text-fg-muted">
      {children}
    </kbd>
  )
}

/* ------------------------------------------------------------------- Badge */

type BadgeTone = 'neutral' | 'brand' | 'success' | 'warning' | 'danger' | 'outline'

const BADGE_TONES: Record<BadgeTone, string> = {
  neutral: 'bg-surface-3 text-fg-muted ring-line',
  brand: 'bg-primary-soft text-primary-soft-fg ring-primary-ring/50',
  success: 'bg-ok-tint text-ok ring-ok-line',
  warning: 'bg-warn-tint text-warn ring-warn-line',
  danger: 'bg-bad-tint text-bad ring-bad-line',
  outline: 'bg-transparent text-fg-muted ring-line-strong',
}

export function Badge({
  tone = 'neutral',
  className,
  ...props
}: HTMLAttributes<HTMLSpanElement> & { tone?: BadgeTone }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset',
        BADGE_TONES[tone],
        className,
      )}
      {...props}
    />
  )
}

/* ------------------------------------------------------------------- Alert */

type AlertTone = 'info' | 'warning' | 'danger' | 'success'

const ALERT_TONES: Record<AlertTone, string> = {
  info: 'border-primary-ring/50 bg-primary-soft text-primary-soft-fg',
  success: 'border-ok-line bg-ok-tint text-ok',
  warning: 'border-warn-line bg-warn-tint text-warn',
  danger: 'border-bad-line bg-bad-tint text-bad',
}

export function Alert({
  tone = 'info',
  title,
  icon,
  children,
  className,
}: {
  tone?: AlertTone
  title?: string
  icon?: ReactNode
  children?: ReactNode
  className?: string
}) {
  return (
    <div
      role={tone === 'danger' ? 'alert' : 'status'}
      className={cn('flex gap-3 rounded-xl border px-4 py-3 text-sm', ALERT_TONES[tone], className)}
    >
      {icon && <span className="mt-0.5 shrink-0">{icon}</span>}
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={cn(title && 'mt-1', 'leading-relaxed')}>{children}</div>}
      </div>
    </div>
  )
}

/* ----------------------------------------------------------------- Spinner */

export function Spinner({ className, label }: { className?: string; label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm text-fg-muted">
      <Loader2 className={cn('size-4 animate-spin', className)} aria-hidden />
      {label && <span>{label}</span>}
    </span>
  )
}

/* ---------------------------------------------------------------- Skeleton */

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('skeleton rounded-lg', className)} aria-hidden />
}

/* ------------------------------------------------------------- ProgressBar */

/**
 * `value` between 0 and 1 fills the track. Omit it for the indeterminate band, which is
 * what a stage that cannot report a fraction should show — a fake creeping fill reads as a
 * promise the job has not made.
 */
export function ProgressBar({
  value,
  className,
  tone = 'primary',
}: {
  value?: number
  className?: string
  tone?: 'primary' | 'ok' | 'bad'
}) {
  const bar = tone === 'ok' ? 'bg-ok' : tone === 'bad' ? 'bg-bad' : 'bg-primary'
  return (
    <div
      className={cn('relative h-1.5 w-full overflow-hidden rounded-full bg-surface-3', className)}
      role="progressbar"
      aria-valuenow={value != null ? Math.round(value * 100) : undefined}
    >
      {value == null ? (
        <div className={cn('absolute inset-y-0 w-1/2 animate-sweep rounded-full', bar)} />
      ) : (
        <div
          className={cn('h-full rounded-full transition-[width] duration-500 ease-out', bar)}
          style={{ width: `${Math.max(0, Math.min(1, value)) * 100}%` }}
        />
      )}
    </div>
  )
}

/** A 0–1 match score as a bar plus its figure, so ranking is readable at a glance. */
export function ScoreBar({ score, className }: { score: number; className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-2', className)}>
      <span className="h-1.5 w-16 overflow-hidden rounded-full bg-surface-3">
        <span
          className="block h-full rounded-full bg-primary"
          style={{ width: `${Math.max(0, Math.min(1, score)) * 100}%` }}
        />
      </span>
      <span className="font-mono text-[11px] font-semibold text-fg-muted tabular-nums">
        {score.toFixed(2)}
      </span>
    </span>
  )
}

/* -------------------------------------------------------------- EmptyState */

export function EmptyState({
  icon,
  title,
  children,
  action,
  className,
}: {
  icon?: ReactNode
  title: string
  children?: ReactNode
  action?: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center rounded-2xl border border-dashed border-line-strong/70 bg-surface-2/40 px-6 py-12 text-center',
        className,
      )}
    >
      {icon && (
        <div className="mb-4 grid size-12 place-items-center rounded-2xl bg-surface text-fg-subtle ring-1 ring-line">
          {icon}
        </div>
      )}
      <p className="font-display text-base font-bold text-fg">{title}</p>
      {children && (
        <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-fg-muted">{children}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

/* ------------------------------------------------------------- Field (r/o) */

/** A read-only extracted field. Renders "not determined" rather than an empty gap, so a
 * missing value is visibly missing. */
export function Field({
  label,
  value,
  className,
}: {
  label: string
  value: string | null | undefined
  className?: string
}) {
  return (
    <div className={className}>
      <Label>{label}</Label>
      {value ? (
        <p className="text-sm leading-relaxed text-fg">{value}</p>
      ) : (
        <p className="text-sm text-warn/80 italic">not determined</p>
      )}
    </div>
  )
}

/* -------------------------------------------------------- SegmentedControl */

export function SegmentedControl<T extends string>({
  value,
  onChange,
  options,
  size = 'md',
  className,
}: {
  value: T
  onChange: (value: T) => void
  options: { value: T; label: string; icon?: ReactNode; title?: string }[]
  size?: 'sm' | 'md'
  className?: string
}) {
  return (
    <div
      role="tablist"
      className={cn(
        'inline-flex items-center gap-0.5 rounded-xl border border-line bg-surface-2 p-1',
        className,
      )}
    >
      {options.map((option) => {
        const active = option.value === value
        return (
          <button
            key={option.value}
            type="button"
            role="tab"
            aria-selected={active}
            title={option.title}
            onClick={() => onChange(option.value)}
            className={cn(
              'inline-flex items-center gap-1.5 rounded-lg font-semibold transition-all',
              size === 'sm' ? 'h-7 px-2.5 text-xs' : 'h-8 px-3 text-[13px]',
              active
                ? 'bg-surface text-fg shadow-card'
                : 'text-fg-subtle hover:text-fg-muted',
            )}
          >
            {option.icon}
            {option.label}
          </button>
        )
      })}
    </div>
  )
}

/* ------------------------------------------------------------------ Toggle */

export function Switch({
  checked,
  onChange,
  label,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
  label: string
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className="inline-flex items-center gap-2.5 text-sm font-medium text-fg-muted"
    >
      <span
        className={cn(
          'relative h-5 w-9 rounded-full transition-colors',
          checked ? 'bg-primary' : 'bg-line-strong',
        )}
      >
        <span
          className={cn(
            'absolute top-0.5 size-4 rounded-full bg-white shadow-sm transition-[left]',
            checked ? 'left-4.5' : 'left-0.5',
          )}
        />
      </span>
      {label}
    </button>
  )
}

/* --------------------------------------------------------------- AspectBox */

/**
 * Mounts an image at the aspect ratio the brief asked for. Campaign visuals are 1:1, 9:16
 * and 16:9, and cropping them to a uniform tile is how a headline ends up cut in half in
 * the gallery.
 */
export function AspectBox({
  ratio = '1:1',
  className,
  children,
}: {
  ratio?: string | null
  className?: string
  children: ReactNode
}) {
  const [w, h] = (ratio ?? '1:1').split(/[:x/]/).map((n) => Number.parseFloat(n))
  const safe = Number.isFinite(w) && Number.isFinite(h) && w > 0 && h > 0 ? `${w} / ${h}` : '1 / 1'
  return (
    <div className={cn('relative w-full overflow-hidden', className)} style={{ aspectRatio: safe }}>
      {children}
    </div>
  )
}

/* -------------------------------------------------------------- AssetImage */

/**
 * An image from `/api/assets/…` that says so when it isn't there.
 *
 * Stored assets and database rows can drift apart — a wiped `storage/` directory against a
 * kept database, a half-restored backup — and the browser's default broken-image glyph on a
 * dark mount reads as "this app is broken" rather than "this file is missing".
 */
export function AssetImage({
  src,
  alt,
  className,
  style,
  draggable,
  label = 'Asset missing',
}: {
  src: string
  alt: string
  className?: string
  style?: CSSProperties
  draggable?: boolean
  label?: string
}) {
  const [failed, setFailed] = useState(false)

  if (failed) {
    return (
      <span
        className={cn(
          'absolute inset-0 flex flex-col items-center justify-center gap-1.5 text-studio-fg-muted',
          className,
        )}
      >
        <svg className="size-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} aria-hidden>
          <path strokeLinecap="round" d="M3 3l18 18M21 15V5a2 2 0 0 0-2-2H9m-4.5.5A2 2 0 0 0 3 5v14a2 2 0 0 0 2 2h14" />
        </svg>
        <span className="px-2 text-center text-[10px] font-semibold">{label}</span>
      </span>
    )
  }

  return (
    <img
      src={src}
      alt={alt}
      className={className}
      style={style}
      draggable={draggable}
      onError={() => setFailed(true)}
      loading="lazy"
    />
  )
}

/* --------------------------------------------------------- Overlay plumbing */

/** Escape to close, and the page behind an overlay must not scroll under it. */
function useOverlay(isOpen: boolean, onClose: () => void) {
  useEffect(() => {
    if (!isOpen) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = previous
      document.removeEventListener('keydown', onKey)
    }
  }, [isOpen, onClose])
}

/* ------------------------------------------------------------------- Modal */

export function Modal({
  isOpen,
  onClose,
  title,
  description,
  children,
  maxWidth = 'max-w-2xl',
}: {
  isOpen: boolean
  onClose: () => void
  title: string
  description?: string
  children: ReactNode
  maxWidth?: string
}) {
  useOverlay(isOpen, onClose)
  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-canvas-deep/70 p-4 backdrop-blur-sm animate-fade sm:items-center"
      onClick={onClose}
      role="presentation"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
        className={cn(
          'relative my-8 w-full overflow-hidden rounded-2xl border border-line bg-surface shadow-pop animate-pop',
          maxWidth,
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-line bg-surface-2/60 px-6 py-4">
          <div className="min-w-0">
            <h3 className="font-display text-base font-bold text-fg">{title}</h3>
            {description && <p className="mt-1 text-xs text-fg-muted">{description}</p>}
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close">
            <X className="size-4.5" aria-hidden />
          </Button>
        </div>
        <div className="scrollbar-slim max-h-[70vh] overflow-y-auto p-6">{children}</div>
      </div>
    </div>
  )
}

/* ---------------------------------------------------------------- Dropzone */

export function Dropzone({
  onFilesSelected,
  accept = 'image/*',
  multiple = false,
  label = 'Drag & drop files here, or click to browse',
  hint = 'PNG, JPG or WebP',
  icon,
  disabled = false,
  busy = false,
  className,
}: {
  onFilesSelected: (files: File[]) => void
  accept?: string
  multiple?: boolean
  label?: string
  hint?: string
  icon?: ReactNode
  disabled?: boolean
  busy?: boolean
  className?: string
}) {
  const [over, setOver] = useState(false)

  return (
    <label
      onDragOver={(event) => {
        event.preventDefault()
        if (!disabled) setOver(true)
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(event) => {
        event.preventDefault()
        setOver(false)
        if (disabled) return
        const files = Array.from(event.dataTransfer.files).filter((f) => f.type.startsWith('image/'))
        if (files.length) onFilesSelected(multiple ? files : files.slice(0, 1))
      }}
      className={cn(
        'group relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-8 text-center transition-all',
        over
          ? 'border-primary bg-primary-soft scale-[1.01]'
          : 'border-line-strong/70 bg-surface-2/50 hover:border-primary hover:bg-primary-soft/50',
        disabled && 'pointer-events-none opacity-50',
        className,
      )}
    >
      <input
        type="file"
        accept={accept}
        multiple={multiple}
        disabled={disabled}
        className="sr-only"
        onChange={(event) => {
          if (event.target.files && event.target.files.length > 0) {
            onFilesSelected(Array.from(event.target.files))
            event.target.value = ''
          }
        }}
      />
      <div className="mb-3 grid size-11 place-items-center rounded-xl bg-surface text-primary shadow-card ring-1 ring-line transition-transform group-hover:scale-105">
        {busy ? (
          <Loader2 className="size-5 animate-spin" aria-hidden />
        ) : (
          (icon ?? (
            <svg className="size-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"
              />
            </svg>
          ))
        )}
      </div>
      <p className="text-sm font-semibold text-fg group-hover:text-primary">{label}</p>
      {hint && <p className="mt-1 text-xs text-fg-subtle">{hint}</p>}
    </label>
  )
}

/* ---------------------------------------------------------------- Lightbox */

export function Lightbox({
  isOpen,
  onClose,
  src,
  alt,
  title,
  downloadName,
}: {
  isOpen: boolean
  onClose: () => void
  src: string
  alt?: string
  title?: string
  downloadName?: string
}) {
  useOverlay(isOpen, onClose)
  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 z-50 flex cursor-zoom-out flex-col items-center justify-center gap-4 bg-studio/95 p-6 backdrop-blur-md animate-fade"
      onClick={onClose}
      role="presentation"
    >
      <div
        className="relative flex max-h-[82vh] max-w-6xl flex-col items-center"
        onClick={(event) => event.stopPropagation()}
      >
        <img
          src={src}
          alt={alt || title || 'Full resolution view'}
          className="max-h-[82vh] w-auto max-w-full rounded-xl object-contain shadow-pop ring-1 ring-white/10"
        />
      </div>
      <div
        className="flex items-center gap-3"
        onClick={(event) => event.stopPropagation()}
      >
        {title && <p className="text-sm font-medium text-studio-fg-muted">{title}</p>}
        {downloadName && (
          <a
            href={src}
            download={downloadName}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-white/10 px-3 text-xs font-semibold text-studio-fg ring-1 ring-white/15 transition-colors hover:bg-white/20"
          >
            Download
          </a>
        )}
        <span className="text-[11px] text-studio-fg-muted/70">Esc to close</span>
      </div>
    </div>
  )
}

export { ToastProvider } from './toast'

/* --------------------------------------------------------------- Disclosure */

/** A collapsible detail block. Used for the concept, the copy deck and the raw prompt —
 * everything that has to be auditable without being in the way. */
export function Disclosure({
  title,
  meta,
  defaultOpen = false,
  children,
}: {
  title: string
  meta?: ReactNode
  defaultOpen?: boolean
  children: ReactNode
}) {
  const id = useId()
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-surface">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-surface-2"
      >
        <svg
          className={cn('size-3.5 shrink-0 text-fg-subtle transition-transform', open && 'rotate-90')}
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={3}
          aria-hidden
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="m9 5 7 7-7 7" />
        </svg>
        <span className="flex-1 text-[13px] font-bold text-fg">{title}</span>
        {meta}
      </button>
      {open && (
        <div id={id} className="border-t border-line px-4 py-4 animate-fade">
          {children}
        </div>
      )}
    </div>
  )
}

/* ------------------------------------------------------------ DefinitionList */

/** Label/value rows — the copy deck and the concept both read as one. */
export function DefinitionList({
  rows,
  className,
}: {
  rows: [string, ReactNode][]
  className?: string
}) {
  return (
    <dl className={cn('divide-y divide-line', className)}>
      {rows.map(([label, value]) => (
        <div key={label} className="flex flex-col gap-1 py-2 sm:flex-row sm:gap-4">
          <dt className="shrink-0 text-[11px] font-bold tracking-[0.06em] text-fg-subtle uppercase sm:w-44 sm:pt-0.5">
            {label}
          </dt>
          {/* These rows render in the 24rem audit column, where a long unbroken value —
              a price line, a URL — would otherwise push past the card edge. */}
          <dd className="min-w-0 flex-1 text-sm leading-relaxed break-words text-fg">{value}</dd>
        </div>
      ))}
    </dl>
  )
}
