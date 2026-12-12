import React, { Suspense, lazy } from 'react';
import { normalizeSymbols } from './symbols.js';

// The Markdown pipeline is the largest dependency; keep it out of the first
// paint (welcome screen) and fetch it in the background instead.
const loadRenderer = () => import('./MarkdownRenderer.jsx');
const MarkdownRenderer = lazy(loadRenderer);

export function preloadMarkdown() {
  loadRenderer().catch(() => {});
}

function PlainText({ text, compact }) {
  return <div className={`${compact ? 'md md-compact' : 'md'} whitespace-pre-wrap`}>{normalizeSymbols(text)}</div>;
}

/**
 * Keeps a message readable when the renderer chunk cannot load (offline, or
 * replaced by a redeploy) or rendering throws: shows the text as written.
 */
export class MarkdownBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) return <PlainText text={this.props.text} compact={this.props.compact} />;
    return this.props.children;
  }
}

export function MarkdownContent({ text, compact = false }) {
  if (!text) return null;
  return (
    <MarkdownBoundary text={text} compact={compact}>
      <Suspense fallback={<PlainText text={text} compact={compact} />}>
        <MarkdownRenderer text={text} compact={compact} />
      </Suspense>
    </MarkdownBoundary>
  );
}
