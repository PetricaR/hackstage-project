// Feature detection and exit animations for top-layer elements (<dialog>, [popover]).

export const supportsPopover =
  typeof HTMLElement !== 'undefined' &&
  'popover' in HTMLElement.prototype &&
  typeof HTMLElement.prototype.showPopover === 'function';

export function isPopoverOpen(el) {
  try {
    return Boolean(el?.matches(':popover-open'));
  } catch {
    return false;
  }
}

export const cssSupports = (...args) =>
  typeof CSS !== 'undefined' && typeof CSS.supports === 'function' && CSS.supports(...args);

let displayTransition;
// Firefox parses `transition-behavior: allow-discrete` without transitioning
// `display`, so probe the computed value instead of trusting CSS.supports().
function canTransitionDisplay() {
  if (displayTransition !== undefined) return displayTransition;
  if (!cssSupports('transition-behavior', 'allow-discrete') || !document.body) return false;
  const probe = document.createElement('div');
  probe.style.cssText = 'transition: display 1s allow-discrete !important; display: block;';
  document.body.appendChild(probe);
  getComputedStyle(probe).display;
  probe.style.display = 'none';
  displayTransition = getComputedStyle(probe).display === 'block';
  probe.remove();
  return displayTransition;
}

const supportsTopLayerExit = () => cssSupports('overlay', 'auto') && canTransitionDisplay();

/**
 * Closes a dialog or hides a popover, letting its CSS exit transition play.
 * Where `overlay` / discrete `display` transitions are unsupported, the element
 * is kept in the top layer with `data-closing` until its animations settle.
 */
export async function closeTopLayer(element) {
  if (!element) return;
  const isOpen = () => (element.tagName === 'DIALOG' ? element.open : isPopoverOpen(element));
  if (!isOpen()) return;
  if (!supportsTopLayerExit()) {
    element.setAttribute('data-closing', '');
    const animations = element.getAnimations?.({ subtree: true }) || [];
    if (animations.length > 0) {
      await Promise.race([
        Promise.allSettled(animations.map((a) => a.finished)),
        new Promise((r) => setTimeout(r, 1000)),
      ]);
    }
    if (!element.hasAttribute('data-closing')) return; // re-opened meanwhile
    element.removeAttribute('data-closing');
  }
  if (!isOpen()) return;
  if (element.tagName === 'DIALOG') element.close();
  else element.hidePopover();
}
