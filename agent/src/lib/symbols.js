/**
 * Gemini writes symbols as LaTeX out of habit — `$\leftarrow$`, `\text{€}`,
 * `m$^2$`, `$\approx 2.100$` — and the chat renders no math, so they reached
 * the user as raw dollars and backslashes. This rewrites symbol-level LaTeX
 * as the Unicode characters it stands for. A formula using a command not
 * listed here is left exactly as written, and so is anything inside code.
 */

// Arrows, relations and operators get spaces around them; the rest attach to
// their neighbours (`150\euro` → `150€`).
const SPACED = new Map(
  Object.entries({
    rightarrow: '→', to: '→', longrightarrow: '→', leftarrow: '←', gets: '←', longleftarrow: '←',
    Rightarrow: '⇒', Longrightarrow: '⇒', implies: '⇒', Leftarrow: '⇐', Longleftarrow: '⇐',
    leftrightarrow: '↔', Leftrightarrow: '⇔', iff: '⇔', uparrow: '↑', downarrow: '↓',
    nearrow: '↗', searrow: '↘', mapsto: '↦',
    approx: '≈', sim: '~', simeq: '≃', equiv: '≡', ne: '≠', neq: '≠',
    le: '≤', leq: '≤', leqslant: '≤', ge: '≥', geq: '≥', geqslant: '≥', ll: '≪', gg: '≫',
    times: '×', cdot: '·', div: '÷', pm: '±', mp: '∓',
  })
);

const ATTACHED = new Map(
  Object.entries({
    euro: '€', texteuro: '€', EUR: '€', pounds: '£', textdollar: '$',
    degree: '°', textdegree: '°', circ: '°', infty: '∞',
    checkmark: '✓', bullet: '•', star: '★', ldots: '…', dots: '…', cdots: '…',
    Delta: 'Δ', delta: 'δ', Sigma: 'Σ', sum: 'Σ', alpha: 'α', beta: 'β', mu: 'μ', pi: 'π', sigma: 'σ',
    quad: ' ', qquad: ' ',
  })
);

const SUPERSCRIPT = {
  0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹',
  '+': '⁺', '-': '⁻', '−': '⁻', '=': '⁼', '(': '⁽', ')': '⁾', n: 'ⁿ', i: 'ⁱ',
};

const SUBSCRIPT = {
  0: '₀', 1: '₁', 2: '₂', 3: '₃', 4: '₄', 5: '₅', 6: '₆', 7: '₇', 8: '₈', 9: '₉',
  '+': '₊', '-': '₋', '−': '₋', '=': '₌', '(': '₍', ')': '₎',
};

// Escaped characters that are also LaTeX syntax (`_`, braces) are parked on
// control characters until the syntax around them has been resolved.
const ESCAPED = { '%': '%', $: '$', '&': '&', '#': '#', _: '\u0001', '{': '\u0002', '}': '\u0003' };
const RESTORE = { '\u0001': '_', '\u0002': '{', '\u0003': '}' };

const TEXT_WRAPPER =
  /\\(?:text|textrm|textbf|textit|textnormal|mathrm|mathbf|mathit|mathsf|mathtt|operatorname|mbox|boldsymbol)\s*\{([^{}]*)\}/g;
const DEGREE = /\^\s*(?:\{\s*(?:\\circ|o)\s*\}|\\circ(?![a-zA-Z])|o(?![a-zA-Z]))/g;

// `$$…$$`, `\[…\]`, `\(…\)`, then `$…$` with Pandoc's rules: no space just
// inside either dollar, and no digit right after the closing one, so prices
// like "$5 și $10" or an escaped `\$` are never taken for math.
const MATH =
  /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(^|[^\\$])\$([^\s$](?:[^$\n]*?[^\s$\\])?)\$(?![$\d])/g;

// Only rewrite what is unmistakably LaTeX; `\[1\]` is an escaped bracket.
const TEXY = /\\[a-zA-Z%$&#,;]|[\^_{}]/;
const NUMERIC = /^[\d\s.,%+\-−]+$/;

// Outside math only longer names, so a stray `\to` or `\pi` in prose stays.
const BARE_COMMAND = /\\([a-zA-Z]{3,})(?![a-zA-Z])/g;
const AREA_UNIT = /\b([kcd]?m)\^([23])(?!\d)/g;

const FENCE_OPEN = /^ {0,3}(`{3,}|~{3,})/;
const FENCE_CLOSE = /^ {0,3}(`{3,}|~{3,})[ \t]*$/;
const INLINE_CODE = /(`+)(?!`)[\s\S]*?[^`]\1(?!`)/g;

function script(body, table, mark) {
  const chars = [...body.trim()];
  if (chars.length && chars.every((c) => c in table)) return chars.map((c) => table[c]).join('');
  const text = chars.join('');
  return /\s/.test(text) ? `${mark}(${text})` : `${mark}${text}`;
}

function operand(body) {
  const text = body.trim();
  return /[\s+\-−]/.test(text) ? `(${text})` : text;
}

/** The plain-text reading of a LaTeX snippet, or null when it uses unknown commands. */
function convertMath(tex) {
  let s = tex
    .replace(/\\\\/g, ' ')
    .replace(/\\([%$&#_{}])/g, (_, c) => ESCAPED[c])
    .replace(/\\[,;: ]|~/g, ' ')
    .replace(/\\!/g, '');
  for (let i = 0; i < 3; i++) s = s.replace(TEXT_WRAPPER, '$1');
  s = s
    .replace(/\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, (_, a, b) => `${operand(a)}/${operand(b)}`)
    .replace(/\\sqrt\s*\{([^{}]*)\}/g, (_, a) => `√${operand(a)}`)
    .replace(/\\(?:left|right|[bB]igg?[lr]?)(?![a-zA-Z])/g, '')
    .replace(DEGREE, '°')
    .replace(/\^\s*(?:\{([^{}]*)\}|([^\s{\\]))/g, (_, group, char) => script(group ?? char, SUPERSCRIPT, '^'))
    .replace(/_\s*(?:\{([^{}]*)\}|([^\s{\\]))/g, (_, group, char) => script(group ?? char, SUBSCRIPT, '_'))
    .replace(/\\([a-zA-Z]+)(?![a-zA-Z])/g, (m, name) =>
      SPACED.has(name) ? ` ${SPACED.get(name)} ` : ATTACHED.get(name) ?? m
    );
  if (/\\[a-zA-Z]/.test(s)) return null;
  return s
    .replace(/[{}]/g, '')
    .replace(/[\u0001-\u0003]/g, (c) => RESTORE[c])
    .replace(/\s+/g, ' ')
    .trim();
}

function fixProse(text) {
  return text
    .replace(MATH, (m, display, bracket, paren, pre, inline) => {
      if (display !== undefined) return convertMath(display) ?? m;
      const tex = bracket ?? paren;
      if (tex !== undefined) return TEXY.test(tex) ? convertMath(tex) ?? m : m;
      if (!TEXY.test(inline) && !NUMERIC.test(inline)) return m;
      const plain = convertMath(inline);
      return plain === null ? m : pre + plain;
    })
    .replace(BARE_COMMAND, (m, name) => SPACED.get(name) ?? ATTACHED.get(name) ?? m)
    .replace(AREA_UNIT, (_, unit, power) => unit + SUPERSCRIPT[power]);
}

function outsideInlineCode(text, fn) {
  let out = '';
  let last = 0;
  for (const m of text.matchAll(INLINE_CODE)) {
    out += fn(text.slice(last, m.index)) + m[0];
    last = m.index + m[0].length;
  }
  return out + fn(text.slice(last));
}

/** Applies `fn` to the prose of a Markdown text, skipping fenced and inline code. */
function mapProse(text, fn) {
  const out = [];
  let prose = [];
  let fence = null;
  const flush = () => {
    if (prose.length) out.push(outsideInlineCode(prose.join('\n'), fn));
    prose = [];
  };
  for (const line of text.split('\n')) {
    if (fence) {
      out.push(line);
      const close = FENCE_CLOSE.exec(line);
      if (close && close[1][0] === fence[0] && close[1].length >= fence.length) fence = null;
      continue;
    }
    const open = FENCE_OPEN.exec(line);
    if (open) {
      flush();
      fence = open[1];
      out.push(line);
    } else {
      prose.push(line);
    }
  }
  flush();
  return out.join('\n');
}

/** Agent Markdown with LaTeX symbols (`$\rightarrow$`, `\text{€}`, `m$^2$`) as Unicode. */
export function normalizeSymbols(text) {
  const source = String(text ?? '');
  return /[\\$^]/.test(source) ? mapProse(source, fixProse) : source;
}
