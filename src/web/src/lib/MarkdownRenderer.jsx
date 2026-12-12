import React, { memo, useMemo } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { normalizeSymbols } from './symbols.js';

// Strikethrough needs `~~`: a single `~` is how answers write "approximately"
// ("~2.100 €/m² … ~2.300 €/m²"), and GFM's default struck out the text between.
const REMARK_PLUGINS = [[remarkGfm, { singleTilde: false }]];

const hastText = (node) => (node.type === 'text' ? node.value : (node.children || []).map(hastText).join(''));

const childElements = (node, ...tags) => (node.children || []).filter((c) => tags.includes(c.tagName));

/** Column count on the table and the column's header on each cell: the narrow card layout needs both. */
function labelCells(table) {
  const rows = childElements(table, 'thead', 'tbody').flatMap((section) => childElements(section, 'tr'));
  const labels = rows.length ? childElements(rows[0], 'th').map((th) => hastText(th).trim()) : [];
  table.properties = { ...table.properties, dataCols: Math.min(labels.length, 5) };
  for (const row of rows) {
    childElements(row, 'td').forEach((td, i) => {
      if (labels[i]) td.properties = { ...td.properties, dataLabel: labels[i] };
    });
  }
}

/** Prepares tables, and turns the `<br>` Gemini writes inside cells into a line break (other HTML stays text). */
function rehypeAnswer() {
  const visit = (node) => {
    if (node.tagName === 'table') labelCells(node);
    node.children?.forEach((child, i) => {
      if (child.type === 'raw' && /^<br\s*\/?>$/i.test(child.value.trim())) {
        node.children[i] = { type: 'element', tagName: 'br', properties: {}, children: [] };
      } else {
        visit(child);
      }
    });
  };
  return visit;
}

const REHYPE_PLUGINS = [rehypeAnswer];

function textOf(children) {
  return React.Children.toArray(children)
    .map((c) => {
      if (typeof c === 'string' || typeof c === 'number') return String(c);
      return React.isValidElement(c) ? textOf(c.props.children) : '';
    })
    .join('');
}

function MdLink({ href, children }) {
  const external = /^https?:\/\//i.test(href || '');
  const label = textOf(children);
  // Listing links must always expose the canonical imobiliare.ro offer URL.
  const showCanonical =
    external && /imobiliare\.ro\/oferta\//i.test(href) && label && !label.includes('imobiliare.ro');
  // A bare URL may break anywhere; worded links wrap like the text around them.
  const bareUrl = /^(https?:\/\/|www\.)\S+$/i.test(label);
  return (
    <a href={href} className={bareUrl ? 'break-all' : undefined} {...(external ? { target: '_blank', rel: 'noopener noreferrer' } : {})}>
      {children}
      {showCanonical && (
        <>
          {' '}
          <span className="text-body-sm text-on-surface-variant break-all">({href})</span>
        </>
      )}
    </a>
  );
}

const BASE_COMPONENTS = {
  a: MdLink,
  // Wide tables and code scroll horizontally: make them keyboard-reachable.
  // In a narrow panel the rows become cards instead (see `.md-table` in index.css).
  table: ({ node, ...props }) => (
    <div className="md-table" tabIndex={0} role="group" aria-label="Tabel">
      <table {...props} />
    </div>
  ),
  td: ({ node, children, ...props }) => (
    <td {...props}>
      <div className="md-cell">{children}</div>
    </td>
  ),
  th: ({ node, ...props }) => <th scope="col" {...props} />,
  pre: ({ node, ...props }) => <pre tabIndex={0} {...props} />,
  img: ({ src, alt }) => <img src={src} alt={alt || ''} loading="lazy" decoding="async" />,
};

/** Smallest ATX heading level the text uses (models often start at `###`). */
function topHeadingLevel(text) {
  let min = 7;
  for (const m of text.matchAll(/^ {0,3}(#{1,6})[ \t]/gm)) min = Math.min(min, m[1].length);
  return min;
}

/**
 * Answers sit under the page h1 and the conversation h2, so the top heading a
 * message uses becomes h3 in the document outline; `md-hN` keeps the authored
 * visual size.
 */
function componentsFor(topLevel) {
  const heading = (level) =>
    function MdHeading({ children }) {
      const Tag = `h${Math.min(Math.max(level - topLevel + 3, 3), 6)}`;
      return <Tag className={`md-h${level}`}>{children}</Tag>;
    };
  return {
    ...BASE_COMPONENTS,
    h1: heading(1),
    h2: heading(2),
    h3: heading(3),
    h4: heading(4),
    h5: heading(5),
    h6: heading(6),
  };
}

const COMPONENTS_BY_TOP_LEVEL = new Map();

/**
 * Renders agent Markdown (GFM: tables, task lists, autolinks, strikethrough).
 * Raw HTML is not rendered and unsafe URL schemes are stripped by react-markdown.
 * Loaded lazily through `markdown.jsx`.
 */
export default memo(function MarkdownRenderer({ text, compact = false }) {
  const source = normalizeSymbols(text);
  const topLevel = topHeadingLevel(source);
  const components = useMemo(() => {
    if (!COMPONENTS_BY_TOP_LEVEL.has(topLevel)) COMPONENTS_BY_TOP_LEVEL.set(topLevel, componentsFor(topLevel));
    return COMPONENTS_BY_TOP_LEVEL.get(topLevel);
  }, [topLevel]);

  return (
    <div className={compact ? 'md md-compact' : 'md'}>
      <ReactMarkdown remarkPlugins={REMARK_PLUGINS} rehypePlugins={REHYPE_PLUGINS} components={components}>
        {source}
      </ReactMarkdown>
    </div>
  );
});
