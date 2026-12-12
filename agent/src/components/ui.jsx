import React, { forwardRef, useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { EllipsisVertical, X } from 'lucide-react';
import { closeTopLayer, cssSupports, isPopoverOpen, supportsPopover } from '../lib/topLayer.js';

const cx = (...classes) => classes.filter(Boolean).join(' ');
export { cx };

const ICON_BUTTON_VARIANTS = {
  standard: 'text-on-surface-variant hover:bg-on-surface/8 active:bg-on-surface/12',
  filled:
    'bg-primary text-on-primary hover:shadow-elevation-1 aria-disabled:bg-on-surface/12 aria-disabled:text-on-surface/38 aria-disabled:shadow-none',
  tonal: 'bg-secondary-container text-on-secondary-container hover:shadow-elevation-1',
  inverse: 'bg-on-surface text-surface hover:opacity-90',
  selected: 'bg-secondary-container text-on-secondary-container',
};

/**
 * M3 icon button. `label` is required: it is the accessible name and the
 * visual tooltip (rendered by <TooltipLayer>, not the `title` attribute).
 * `softDisabled` keeps the button focusable and discoverable (aria-disabled).
 */
export const IconButton = forwardRef(function IconButton(
  { icon: Icon, label, variant = 'standard', size = 'md', className, iconClassName, badge, softDisabled, onClick, ...rest },
  ref
) {
  const dims =
    size === 'sm'
      ? 'h-8 w-8 [@media(pointer:coarse)]:h-10 [@media(pointer:coarse)]:w-10'
      : size === 'lg'
        ? 'h-12 w-12'
        : 'h-10 w-10 [@media(pointer:coarse)]:h-12 [@media(pointer:coarse)]:w-12';
  const iconDims = size === 'sm' ? 'h-[18px] w-[18px]' : 'h-5 w-5';
  return (
    <button
      ref={ref}
      type="button"
      aria-label={label}
      data-tooltip={label}
      aria-disabled={softDisabled ? 'true' : undefined}
      onClick={softDisabled ? (e) => e.preventDefault() : onClick}
      className={cx(
        'relative inline-flex shrink-0 items-center justify-center rounded-full transition-[background-color,box-shadow,color] duration-200 ease-standard',
        'disabled:pointer-events-none disabled:text-on-surface/38 aria-disabled:cursor-default aria-disabled:text-on-surface/38 aria-disabled:hover:bg-transparent',
        dims,
        ICON_BUTTON_VARIANTS[variant],
        className
      )}
      {...rest}
    >
      <Icon aria-hidden="true" className={cx(iconDims, iconClassName)} />
      {badge ? (
        <span className="absolute right-0.5 top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-error px-1 text-[10px] font-medium leading-none text-on-error">
          {badge > 99 ? '99+' : badge}
        </span>
      ) : null}
    </button>
  );
});

const BUTTON_VARIANTS = {
  filled: 'bg-primary text-on-primary hover:shadow-elevation-1 disabled:bg-on-surface/12 disabled:text-on-surface/38 disabled:shadow-none',
  tonal: 'bg-secondary-container text-on-secondary-container hover:shadow-elevation-1 disabled:bg-on-surface/12 disabled:text-on-surface/38',
  outlined: 'border border-outline text-primary hover:bg-primary/8 disabled:border-on-surface/12 disabled:text-on-surface/38',
  text: 'text-primary hover:bg-primary/8 disabled:text-on-surface/38',
  danger: 'bg-error text-on-error hover:shadow-elevation-1',
};

export const Button = forwardRef(function Button(
  { variant = 'filled', icon: Icon, trailingIcon: TrailingIcon, size = 'md', className, children, type = 'button', ...rest },
  ref
) {
  const dims = size === 'sm' ? 'min-h-8 px-3 text-label-md gap-1.5' : 'min-h-10 px-5 text-label-lg gap-2';
  return (
    <button
      ref={ref}
      type={type}
      className={cx(
        'inline-flex shrink-0 items-center justify-center whitespace-nowrap rounded-full border border-transparent transition-[background-color,box-shadow,color] duration-200 ease-standard',
        dims,
        Icon && size !== 'sm' && 'pl-4',
        BUTTON_VARIANTS[variant],
        className
      )}
      {...rest}
    >
      {Icon && <Icon aria-hidden="true" className={size === 'sm' ? 'h-4 w-4' : 'h-[18px] w-[18px]'} />}
      {children}
      {TrailingIcon && <TrailingIcon aria-hidden="true" className="h-4 w-4" />}
    </button>
  );
});

/**
 * Indeterminate activity indicator on the native <progress> element, so
 * assistive tech gets busy semantics when `label` is given; decorative
 * instances are hidden. Styled as a ring in index.css (.md-spinner).
 */
export function Spinner({ className = 'h-4 w-4', label }) {
  return (
    <progress
      className={cx('md-spinner', className)}
      {...(label ? { 'aria-label': label } : { 'aria-hidden': 'true' })}
    />
  );
}

/** Gemini-style four-point sparkle used as the agent's avatar and brand mark. */
export function AiMark({ className = 'h-6 w-6', animated = false }) {
  const id = useId().replace(/:/g, '');
  return (
    <svg viewBox="0 0 24 24" className={cx(className, animated && 'spin-slow')} aria-hidden="true">
      <defs>
        <linearGradient id={`ai-${id}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#4285F4" />
          <stop offset="0.55" stopColor="#9B72CB" />
          <stop offset="1" stopColor="#D96570" />
        </linearGradient>
      </defs>
      <path
        fill={`url(#ai-${id})`}
        d="M12 2c.4 4.9 5.1 9.6 10 10-4.9.4-9.6 5.1-10 10-.4-4.9-5.1-9.6-10-10 4.9-.4 9.6-5.1 10-10z"
      />
    </svg>
  );
}

/**
 * M3 basic dialog on the native <dialog> element: showModal() gives focus
 * containment, Escape handling and an inert page; closedby="any" adds
 * light-dismiss (with a click-outside fallback). Every close request is
 * routed through closeTopLayer() so the exit transition plays.
 */
export function Dialog({ open, onClose, title, description, children, actions, icon }) {
  const ref = useRef(null);
  const titleId = useId();
  const descId = useId();
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  // Keep the last content on screen while the exit transition runs.
  const lastRef = useRef(null);
  if (open) lastRef.current = { title, description, children, actions, icon };
  const content = lastRef.current;

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) {
      d.removeAttribute('data-closing');
      try {
        d.showModal();
      } catch {
        d.setAttribute('open', '');
      }
    } else if (!open && d.open) {
      closeTopLayer(d);
    }
  }, [open]);

  useEffect(() => {
    const d = ref.current;
    if (!d) return undefined;
    const requestClose = () => onCloseRef.current?.();
    const handleCancel = (event) => {
      // Esc / light dismiss: close through state so the exit animates.
      event.preventDefault();
      requestClose();
    };
    const handleClick = (event) => {
      if (event.target !== d) return;
      const r = d.getBoundingClientRect();
      const inside = r.top <= event.clientY && event.clientY <= r.bottom && r.left <= event.clientX && event.clientX <= r.right;
      if (!inside) requestClose();
    };
    const supportsClosedBy = typeof HTMLDialogElement !== 'undefined' && 'closedBy' in HTMLDialogElement.prototype;
    d.addEventListener('cancel', handleCancel);
    d.addEventListener('close', requestClose);
    if (!supportsClosedBy) d.addEventListener('click', handleClick);
    return () => {
      d.removeEventListener('cancel', handleCancel);
      d.removeEventListener('close', requestClose);
      d.removeEventListener('click', handleClick);
    };
  }, []);

  const Icon = content?.icon;
  return (
    <dialog
      ref={ref}
      className="md-dialog"
      closedby="any"
      aria-labelledby={titleId}
      aria-describedby={content?.description ? descId : undefined}
    >
      {content && (
        <div className="flex flex-col gap-4 p-6">
          {Icon && <Icon aria-hidden="true" className="mx-auto h-6 w-6 text-on-surface-variant" />}
          <h2 id={titleId} className={cx('text-headline-sm text-on-surface', Icon && 'text-center')}>
            {content.title}
          </h2>
          {content.description && (
            <p id={descId} className="text-body-md text-on-surface-variant">
              {content.description}
            </p>
          )}
          {content.children}
          {content.actions && <div className="mt-2 flex justify-end gap-2">{content.actions}</div>}
        </div>
      )}
    </dialog>
  );
}

function showLayer(el) {
  if (!el) return;
  el.removeAttribute('data-closing');
  if (supportsPopover) {
    if (!isPopoverOpen(el)) el.showPopover();
  } else {
    el.setAttribute('data-open', '');
  }
}

function hideLayer(el) {
  if (!el) return;
  if (supportsPopover) closeTopLayer(el);
  else el.removeAttribute('data-open');
}

/**
 * M3 snackbar as a manual popover (top layer, no light dismiss), positioned
 * just above the composer. Announcements go through the app's single live
 * region, so this element is not itself a live region.
 */
export function Snackbar({ snack, onDismiss, anchor }) {
  const ref = useRef(null);
  const [current, setCurrent] = useState(snack);

  useEffect(() => {
    if (snack) {
      setCurrent(snack);
      showLayer(ref.current);
    } else {
      hideLayer(ref.current);
    }
  }, [snack]);

  const style = anchor
    ? { left: anchor.left, width: anchor.width, bottom: anchor.bottom }
    : { left: 0, width: '100%', bottom: 112 };

  return (
    <div ref={ref} className="md-snackbar" style={style} {...(supportsPopover ? { popover: 'manual' } : {})}>
      {current && (
        <div className="mx-auto flex min-h-12 w-full max-w-[34rem] items-center gap-2 rounded-xl border border-transparent bg-inverse-surface py-1.5 pl-4 pr-2 text-inverse-on-surface shadow-elevation-3">
          <p className="flex-1 py-1.5 text-body-md">{current.message}</p>
          {current.action && (
            <button
              type="button"
              onClick={() => {
                current.action.onClick();
                onDismiss();
              }}
              className="min-h-9 shrink-0 rounded-full px-3 text-label-lg text-inverse-primary hover:bg-inverse-primary/8"
            >
              {current.action.label}
            </button>
          )}
          <button
            type="button"
            onClick={onDismiss}
            aria-label="Închide notificarea"
            data-tooltip="Închide"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full hover:bg-inverse-on-surface/8"
          >
            <X aria-hidden="true" className="h-[18px] w-[18px]" />
          </button>
        </div>
      )}
    </div>
  );
}

const MENU_WIDTH = 208;
const MENU_ITEM_HEIGHT = 48;
const supportsAnchorPositioning = cssSupports('position-area', 'block-end') && cssSupports('anchor-name', '--a');

const menuHeight = (itemCount) => itemCount * MENU_ITEM_HEIGHT + 18; // items + padding + border
const fitsBelow = (r, itemCount) => r.bottom + 4 + menuHeight(itemCount) <= window.innerHeight;

function placeBelow(trigger, menu, itemCount) {
  const r = trigger.getBoundingClientRect();
  const height = menu?.offsetHeight || menuHeight(itemCount);
  const below = fitsBelow(r, itemCount);
  return {
    top: below ? r.bottom + 4 : Math.max(8, r.top - height - 4),
    left: Math.min(Math.max(8, r.right - MENU_WIDTH), window.innerWidth - MENU_WIDTH - 8),
  };
}

/**
 * M3 overflow menu (⋮) implementing the ARIA menu-button contract (arrow
 * keys, Home/End, Escape, Tab). Uses the Popover API with `popovertarget`
 * (top layer, light dismiss, focus return) and CSS anchor positioning where
 * available; falls back to fixed positioning computed from the trigger.
 */
export function OverflowMenu({ label, items, className }) {
  const rawId = useId().replace(/[^a-zA-Z0-9]/g, '');
  const menuId = `menu-${rawId}`;
  const anchorName = `--menu-${rawId}`;
  const btnRef = useRef(null);
  const menuRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [fallbackPos, setFallbackPos] = useState(null);

  const menuItems = () => [...(menuRef.current?.querySelectorAll('[role="menuitem"]') || [])];

  const close = (refocus) => {
    // Instant: a native popovertarget click during an animated close would re-toggle it.
    if (supportsPopover) menuRef.current?.hidePopover?.();
    else {
      setFallbackPos(null);
      setOpen(false);
    }
    if (refocus) btnRef.current?.focus();
  };

  // Popover path: position before opening, sync state, move focus in.
  useEffect(() => {
    const menu = menuRef.current;
    if (!supportsPopover || !menu) return undefined;
    const onBeforeToggle = (e) => {
      if (e.newState !== 'open') return;
      if (supportsAnchorPositioning) {
        // Flip above the trigger when there is no room below.
        menu.toggleAttribute('data-flip', !fitsBelow(btnRef.current.getBoundingClientRect(), items.length));
        return;
      }
      const pos = placeBelow(btnRef.current, null, items.length);
      menu.style.top = `${pos.top}px`;
      menu.style.left = `${pos.left}px`;
    };
    const onToggle = (e) => {
      const isOpen = e.newState === 'open';
      setOpen(isOpen);
      if (isOpen) menuItems()[0]?.focus();
    };
    menu.addEventListener('beforetoggle', onBeforeToggle);
    menu.addEventListener('toggle', onToggle);
    return () => {
      menu.removeEventListener('beforetoggle', onBeforeToggle);
      menu.removeEventListener('toggle', onToggle);
    };
  }, [items.length]);

  // Fallback path (no Popover API): manual outside-click and viewport handling.
  useEffect(() => {
    if (supportsPopover || !open) return undefined;
    menuItems()[0]?.focus();
    const onPointer = (e) => {
      if (!menuRef.current?.contains(e.target) && !btnRef.current?.contains(e.target)) close(false);
    };
    const onViewportChange = () => close(false);
    document.addEventListener('pointerdown', onPointer, true);
    window.addEventListener('resize', onViewportChange);
    window.addEventListener('scroll', onViewportChange, true);
    return () => {
      document.removeEventListener('pointerdown', onPointer, true);
      window.removeEventListener('resize', onViewportChange);
      window.removeEventListener('scroll', onViewportChange, true);
    };
  }, [open]);

  const onMenuKeyDown = (e) => {
    const list = menuItems();
    const idx = list.indexOf(document.activeElement);
    const focusAt = (i) => list[(i + list.length) % list.length]?.focus();
    if (e.key === 'ArrowDown') focusAt(idx + 1);
    else if (e.key === 'ArrowUp') focusAt(idx - 1);
    else if (e.key === 'Home') focusAt(0);
    else if (e.key === 'End') focusAt(list.length - 1);
    else if (e.key === 'Escape' || e.key === 'Tab') close(true);
    else return;
    e.preventDefault();
    e.stopPropagation();
  };

  const toggleFallback = () => {
    if (open) return close(false);
    setFallbackPos(placeBelow(btnRef.current, null, items.length));
    setOpen(true);
  };

  const rendered = supportsPopover || open;

  return (
    <>
      <IconButton
        ref={btnRef}
        size="sm"
        icon={EllipsisVertical}
        label={label}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        className={className}
        style={supportsAnchorPositioning ? { anchorName } : undefined}
        {...(supportsPopover ? { popovertarget: menuId } : { onClick: toggleFallback })}
      />
      {rendered && (
        <div
          ref={menuRef}
          id={menuId}
          role="menu"
          aria-label={label}
          onKeyDown={onMenuKeyDown}
          {...(supportsPopover ? { popover: 'auto' } : { 'data-open': '' })}
          style={{
            width: MENU_WIDTH,
            ...(supportsAnchorPositioning ? { positionAnchor: anchorName } : {}),
            ...(!supportsPopover && fallbackPos ? { top: fallbackPos.top, left: fallbackPos.left } : {}),
          }}
          className="md-menu rounded-xl border border-transparent bg-surface-container py-2 shadow-elevation-2"
        >
          {items.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.label}
                type="button"
                role="menuitem"
                tabIndex={-1}
                onClick={() => {
                  close(false);
                  item.onSelect();
                }}
                className={cx(
                  'flex h-12 w-full items-center gap-3 px-4 text-left text-label-lg transition-colors hover:bg-on-surface/8 focus-visible:bg-on-surface/12 focus-visible:outline-offset-[-2px]',
                  item.danger ? 'text-error' : 'text-on-surface'
                )}
              >
                {Icon && <Icon aria-hidden="true" className="h-5 w-5" />}
                {item.label}
              </button>
            );
          })}
        </div>
      )}
    </>
  );
}

/**
 * One shared tooltip for every element with `data-tooltip` (replaces the
 * `title` attribute). Meets WCAG 1.4.13: dismissible with Escape, hoverable,
 * persistent while hovered/focused. Visual only (aria-hidden): the trigger's
 * accessible name already carries the same text.
 */
export function TooltipLayer() {
  const ref = useRef(null);
  const [tip, setTip] = useState(null);
  const targetRef = useRef(null);
  const showTimer = useRef(0);
  const hideTimer = useRef(0);

  useEffect(() => {
    const open = (target) => {
      const text = target.getAttribute('data-tooltip');
      if (!text || !target.isConnected) return;
      targetRef.current = target;
      setTip({ text, target });
    };
    const close = () => {
      clearTimeout(showTimer.current);
      clearTimeout(hideTimer.current);
      if (!targetRef.current) return;
      targetRef.current = null;
      setTip(null);
    };
    const scheduleHide = () => {
      clearTimeout(hideTimer.current);
      hideTimer.current = setTimeout(close, 120);
    };
    const onPointerOver = (e) => {
      if (e.pointerType === 'touch') return;
      if (ref.current?.contains(e.target)) {
        clearTimeout(hideTimer.current); // hoverable: pointer moved onto the tooltip
        return;
      }
      const target = e.target.closest?.('[data-tooltip]');
      if (!target) {
        clearTimeout(showTimer.current);
        if (targetRef.current) scheduleHide();
        return;
      }
      clearTimeout(hideTimer.current);
      if (target === targetRef.current) return;
      clearTimeout(showTimer.current);
      // Show instantly when moving between tooltipped controls, else after a delay.
      showTimer.current = setTimeout(() => open(target), targetRef.current ? 0 : 500);
    };
    const onPointerOut = (e) => {
      if (!e.relatedTarget) scheduleHide();
    };
    const onFocusIn = (e) => {
      const target = e.target.closest?.('[data-tooltip]');
      if (!target) return;
      let keyboard = false;
      try {
        keyboard = target.matches(':focus-visible');
      } catch {
        keyboard = false;
      }
      if (keyboard) {
        clearTimeout(showTimer.current);
        open(target);
      }
    };
    const onFocusOut = (e) => {
      if (targetRef.current && e.target === targetRef.current) close();
    };
    const onKey = (e) => {
      if (e.key === 'Escape') close();
    };
    document.addEventListener('pointerover', onPointerOver);
    document.addEventListener('pointerout', onPointerOut);
    document.addEventListener('focusin', onFocusIn);
    document.addEventListener('focusout', onFocusOut);
    document.addEventListener('keydown', onKey, true);
    document.addEventListener('pointerdown', close, true);
    window.addEventListener('scroll', close, true);
    window.addEventListener('resize', close);
    return () => {
      clearTimeout(showTimer.current);
      clearTimeout(hideTimer.current);
      document.removeEventListener('pointerover', onPointerOver);
      document.removeEventListener('pointerout', onPointerOut);
      document.removeEventListener('focusin', onFocusIn);
      document.removeEventListener('focusout', onFocusOut);
      document.removeEventListener('keydown', onKey, true);
      document.removeEventListener('pointerdown', close, true);
      window.removeEventListener('scroll', close, true);
      window.removeEventListener('resize', close);
    };
  }, []);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (!tip) {
      if (supportsPopover) {
        if (isPopoverOpen(el)) el.hidePopover();
      } else el.removeAttribute('data-open');
      return;
    }
    showLayer(el);
    const r = tip.target.getBoundingClientRect();
    const w = el.offsetWidth;
    const h = el.offsetHeight;
    let top = r.bottom + 6;
    if (top + h > window.innerHeight - 8) top = r.top - h - 6;
    const left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), window.innerWidth - w - 8);
    el.style.top = `${Math.max(8, top)}px`;
    el.style.left = `${left}px`;
  }, [tip]);

  return (
    <div ref={ref} className="md-tooltip" aria-hidden="true" {...(supportsPopover ? { popover: 'manual' } : {})}>
      {tip?.text}
    </div>
  );
}

export function EmptyState({ icon: Icon, title, children }) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-surface-container-high text-on-surface-variant">
        <Icon aria-hidden="true" className="h-6 w-6" />
      </div>
      <p className="text-title-sm text-on-surface">{title}</p>
      {children && <p className="mt-1 max-w-xs text-body-md text-on-surface-variant">{children}</p>}
    </div>
  );
}
