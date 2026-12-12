import React, { useCallback, useEffect, useRef } from 'react';
import { cssSupports } from '../lib/topLayer.js';
import { useModalSurface } from '../lib/hooks.js';

const supportsInitialTarget = cssSupports('scroll-initial-target', 'nearest');
const supportsScrollTimeline = cssSupports('animation-timeline: scroll()');
const nextFrames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));

/**
 * Modal drawer for small screens. A horizontal scroll-snap container holds the
 * sheet and a viewport-wide spacer, so swiping the sheet away is native
 * scrolling (momentum, interruption) rather than a scripted tween. An
 * IntersectionObserver on the sheet is the single source of truth for
 * "fully open" / "fully closed", whichever way the sheet moved.
 */
export function SwipeDrawer({ side = 'left', open, onClose, label, width, children }) {
  const rootRef = useRef(null);
  const scrollerRef = useRef(null);
  const sheetRef = useRef(null);
  const openRef = useRef(open);
  const openedAtRef = useRef(0);
  const onCloseRef = useRef(onClose);
  openRef.current = open;
  onCloseRef.current = onClose;

  const positions = useCallback(() => {
    const sc = scrollerRef.current;
    const max = sc.scrollWidth - sc.clientWidth;
    return side === 'left' ? { open: 0, closed: max } : { open: max, closed: 0 };
  }, [side]);

  // A fixed, high z-index layer (the guide's no-popover variant) is enough here:
  // dialogs, menus and the snackbar are top-layer popovers and render above it.
  const isShown = useCallback(() => Boolean(rootRef.current?.hasAttribute('data-open')), []);

  const show = useCallback(() => {
    rootRef.current?.setAttribute('data-open', '');
  }, []);

  const hide = useCallback(() => {
    rootRef.current?.removeAttribute('data-open');
  }, []);

  // Pixels of the sheet still on screen (0 once it has been swiped away).
  const sheetVisiblePx = useCallback(() => {
    const sheet = sheetRef.current;
    if (!sheet) return 0;
    const r = sheet.getBoundingClientRect();
    return Math.max(0, Math.min(r.right, window.innerWidth) - Math.max(r.left, 0));
  }, []);

  // Single exit path for every way the sheet can leave (swipe, Escape, tap, programmatic).
  const settleIfClosed = useCallback(() => {
    if (!isShown() || sheetVisiblePx() >= 1) return;
    hide();
    if (openRef.current) onCloseRef.current();
  }, [isShown, sheetVisiblePx, hide]);

  useEffect(() => {
    const scroller = scrollerRef.current;
    if (!rootRef.current || !scroller) return undefined;
    let cancelled = false;
    if (open) {
      openedAtRef.current = performance.now();
      show();
      (async () => {
        if (!supportsInitialTarget) {
          // Start from the closed stop so the slide-in is visible.
          scroller.scrollTo({ left: positions().closed, behavior: 'instant' });
          await nextFrames();
        }
        if (!cancelled) scroller.scrollTo({ left: positions().open, behavior: 'auto' });
      })();
    } else if (isShown()) {
      // Already off screen (nothing left to animate) or no observer: hide now.
      if (sheetVisiblePx() < 1 || typeof IntersectionObserver === 'undefined') hide();
      else scroller.scrollTo({ left: positions().closed, behavior: 'auto' });
    }
    return () => {
      cancelled = true;
    };
  }, [open, show, hide, positions, isShown, sheetVisiblePx]);

  // Called after the effect above so the layer is shown before focus moves in.
  useModalSurface(open, onClose, true, sheetRef);

  useEffect(() => {
    const root = rootRef.current;
    const sheet = sheetRef.current;
    if (!root || !sheet || typeof IntersectionObserver === 'undefined') return undefined;
    const visible = 1 / Math.max(window.innerWidth, 1);
    const io = new IntersectionObserver(
      (entries) => {
        const entry = entries[entries.length - 1];
        // Ignore the observer's first report while the opening scroll starts.
        if (entry.intersectionRatio < visible && performance.now() - openedAtRef.current > 600) settleIfClosed();
      },
      { root, threshold: [visible, 1] }
    );
    io.observe(sheet);
    return () => io.disconnect();
  }, [settleIfClosed]);

  // When a swipe comes to rest, settle the state from geometry; also drives the
  // backdrop fade where scroll-driven animations are unsupported.
  useEffect(() => {
    const scroller = scrollerRef.current;
    const root = rootRef.current;
    if (!scroller || !root) return undefined;
    let timer = 0;
    const onScroll = () => {
      clearTimeout(timer);
      timer = setTimeout(settleIfClosed, 150);
      if (supportsScrollTimeline) return;
      const { closed } = positions();
      const max = Math.max(scroller.scrollWidth - scroller.clientWidth, 1);
      // 0 at the closed stop, 1 fully open (same mapping as the scroll-driven keyframes).
      const ratio = Math.abs(scroller.scrollLeft - closed) / max;
      root.style.setProperty('--drawer-backdrop', String(Math.min(Math.max(ratio, 0), 1)));
    };
    scroller.addEventListener('scroll', onScroll, { passive: true });
    return () => {
      clearTimeout(timer);
      scroller.removeEventListener('scroll', onScroll);
    };
  }, [positions, settleIfClosed]);

  return (
    <div
      ref={rootRef}
      className="md-drawer"
      data-side={side}
      style={{ '--drawer-width': width }}
      onClick={(e) => {
        // Tap on the dimmed area dismisses.
        if (!sheetRef.current?.contains(e.target)) onClose();
      }}
    >
      <div ref={scrollerRef} className="md-drawer-scroller">
        <div ref={sheetRef} className="md-drawer-sheet" role="dialog" aria-modal="true" aria-label={label} tabIndex={-1}>
          {children}
        </div>
      </div>
    </div>
  );
}
