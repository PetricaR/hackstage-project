import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';

export const storage = {
  get(key, fallback = null) {
    try {
      const v = window.localStorage.getItem(key);
      return v === null ? fallback : v;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      if (value === null || value === undefined || value === '') window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, String(value));
    } catch {
      // storage unavailable (private mode, blocked site data): preference is not persisted
    }
  },
};

function matches(query) {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? window.matchMedia(query).matches
    : false;
}

export function useMediaQuery(query) {
  const [value, setValue] = useState(() => matches(query));
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return undefined;
    const mql = window.matchMedia(query);
    const onChange = () => setValue(mql.matches);
    onChange();
    mql.addEventListener?.('change', onChange);
    return () => mql.removeEventListener?.('change', onChange);
  }, [query]);
  return value;
}

/** A callback with a stable identity that always sees the latest props/state. */
export function useStableCallback(fn) {
  const ref = useRef(fn);
  useLayoutEffect(() => {
    ref.current = fn;
  });
  return useCallback((...args) => ref.current(...args), []);
}

const THEME_KEY = 'imobiliare_studio_theme';
const THEME_ORDER = ['system', 'light', 'dark'];

export function useTheme() {
  const [theme, setTheme] = useState(() => {
    const t = storage.get(THEME_KEY);
    return t === 'light' || t === 'dark' ? t : 'system';
  });

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'system') delete root.dataset.theme;
    else root.dataset.theme = theme;
    storage.set(THEME_KEY, theme === 'system' ? null : theme);
  }, [theme]);

  const cycleTheme = useCallback(() => {
    setTheme((t) => THEME_ORDER[(THEME_ORDER.indexOf(t) + 1) % THEME_ORDER.length]);
  }, []);

  return { theme, cycleTheme };
}

/**
 * Modal-surface behaviour shared by the navigation drawer and side sheet on
 * small screens: Escape closes, focus moves in on open and back to the
 * opener on close.
 */
export function useModalSurface(open, onClose, enabled = true, externalRef = null) {
  const ownRef = useRef(null);
  const surfaceRef = externalRef || ownRef;
  const openerRef = useRef(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!enabled || !open) return undefined;
    openerRef.current = document.activeElement;
    const surface = surfaceRef.current;
    const first = surface?.querySelector(
      'button:not([disabled]), [href], input:not([disabled]), textarea, [tabindex]:not([tabindex="-1"])'
    );
    (first || surface)?.focus({ preventScroll: true });

    const dialogOnTop = () => {
      try {
        return Boolean(document.querySelector('dialog:modal'));
      } catch {
        return Boolean(document.querySelector('dialog[open]'));
      }
    };
    const onKey = (e) => {
      // A modal dialog opened from the drawer handles its own Escape.
      if (e.key === 'Escape' && !dialogOnTop()) {
        e.stopPropagation();
        onCloseRef.current();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      const opener = openerRef.current;
      if (opener && typeof opener.focus === 'function' && document.contains(opener)) {
        opener.focus({ preventScroll: true });
      }
    };
  }, [open, enabled, surfaceRef]);

  return surfaceRef;
}

/** Spreadable attribute that makes a subtree inert (React 18 has no `inert` prop). */
export const inertProps = (isInert) => (isInert ? { inert: '' } : {});
