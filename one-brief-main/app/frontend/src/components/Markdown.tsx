/**
 * A small markdown renderer for brief text.
 *
 * Stage 2 is instructed to format the brief with headings and bullet points, so the refined
 * text comes back as markdown — and rendering it as pre-wrapped source means the marketer
 * reads their own brief with the syntax still in it. The subset handled here is exactly what
 * that prompt can produce: headings, lists, emphasis, quotes, rules and links. That is what
 * makes this fifty lines of parsing rather than a parser dependency.
 *
 * Nothing here renders raw HTML — every node is a React element built from matched text — so
 * model output can't inject markup into the page.
 */

import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

type Block =
  | { type: 'heading'; level: number; text: string }
  | { type: 'paragraph'; lines: string[] }
  | { type: 'list'; ordered: boolean; items: string[] }
  | { type: 'quote'; lines: string[] }
  | { type: 'rule' }

const INLINE = /(\*\*[^*]+\*\*|__[^_]+__|\*[^*\n]+\*|`[^`]+`|\[[^\]]+\]\([^)\s]+\))/

/** Bold, italic, code and links, left as plain text when nothing matches. */
function inline(text: string): ReactNode[] {
  return text
    .split(INLINE)
    .filter((part) => part !== '')
    .map((part, index) => {
      if (/^(\*\*|__).+\1$/.test(part)) {
        return (
          <strong key={index} className="font-bold text-fg">
            {part.slice(2, -2)}
          </strong>
        )
      }
      if (/^\*.+\*$/.test(part)) return <em key={index}>{part.slice(1, -1)}</em>
      if (/^`.+`$/.test(part)) {
        return (
          <code key={index} className="rounded bg-surface-3 px-1 py-0.5 font-mono text-[0.85em]">
            {part.slice(1, -1)}
          </code>
        )
      }
      const link = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(part)
      if (link) {
        return (
          <a
            key={index}
            href={link[2]}
            target="_blank"
            rel="noreferrer"
            className="text-primary underline underline-offset-2"
          >
            {link[1]}
          </a>
        )
      }
      return part
    })
}

function parse(source: string): Block[] {
  const blocks: Block[] = []
  let paragraph: string[] = []
  let quote: string[] = []
  let list: { ordered: boolean; items: string[] } | null = null

  const flush = () => {
    if (paragraph.length) {
      blocks.push({ type: 'paragraph', lines: paragraph })
      paragraph = []
    }
    if (quote.length) {
      blocks.push({ type: 'quote', lines: quote })
      quote = []
    }
    if (list) {
      blocks.push({ type: 'list', ordered: list.ordered, items: list.items })
      list = null
    }
  }

  for (const raw of source.replace(/\r\n/g, '\n').split('\n')) {
    const line = raw.trim()

    if (!line) {
      flush()
      continue
    }

    const heading = /^(#{1,4})\s+(.*)$/.exec(line)
    if (heading) {
      flush()
      blocks.push({ type: 'heading', level: heading[1].length, text: heading[2] })
      continue
    }

    if (/^([-*_])\1{2,}$/.test(line)) {
      flush()
      blocks.push({ type: 'rule' })
      continue
    }

    const bullet = /^[-*•]\s+(.*)$/.exec(line)
    const ordered = bullet ? null : /^\d+[.)]\s+(.*)$/.exec(line)
    if (bullet || ordered) {
      const wanted = Boolean(ordered)
      if (!list || list.ordered !== wanted) {
        flush()
        list = { ordered: wanted, items: [] }
      }
      list.items.push((bullet ?? ordered)![1])
      continue
    }

    const quoted = /^>\s?(.*)$/.exec(line)
    if (quoted) {
      if (!quote.length) flush()
      quote.push(quoted[1])
      continue
    }

    // An unmarked, indented line continues the list item above it rather than starting a
    // paragraph in the middle of the list.
    if (list && /^\s{2,}/.test(raw)) {
      list.items[list.items.length - 1] += ` ${line}`
      continue
    }

    // A plain line ends whatever block was open, or `flush` would emit the two out of order.
    if (list || quote.length) flush()
    paragraph.push(line)
  }

  flush()
  return blocks
}

const HEADING_SIZES: Record<number, string> = {
  1: 'text-[15px]',
  2: 'text-sm',
  3: 'text-[13px]',
  4: 'text-[13px]',
}

/** Renders `source` as markdown. Falls back to the plain text when there is no markup. */
export function Markdown({ source, className }: { source: string; className?: string }) {
  const blocks = parse(source)

  return (
    <div className={cn('space-y-2.5 text-sm leading-relaxed', className)}>
      {blocks.map((block, index) => {
        switch (block.type) {
          case 'heading':
            return (
              <p
                key={index}
                className={cn(
                  'font-display font-bold text-fg first:mt-0',
                  block.level > 1 && 'mt-3.5',
                  HEADING_SIZES[block.level],
                )}
              >
                {inline(block.text)}
              </p>
            )

          case 'list':
            return block.ordered ? (
              <ol key={index} className="ml-4 list-decimal space-y-1 marker:text-fg-subtle">
                {block.items.map((item, i) => (
                  <li key={i} className="pl-1">
                    {inline(item)}
                  </li>
                ))}
              </ol>
            ) : (
              <ul key={index} className="ml-4 list-disc space-y-1 marker:text-fg-subtle">
                {block.items.map((item, i) => (
                  <li key={i} className="pl-1">
                    {inline(item)}
                  </li>
                ))}
              </ul>
            )

          case 'quote':
            return (
              <blockquote
                key={index}
                className="border-l-2 border-line-strong pl-3 text-fg-muted italic"
              >
                {inline(block.lines.join(' '))}
              </blockquote>
            )

          case 'rule':
            return <hr key={index} className="border-line" />

          default:
            return (
              <p key={index}>
                {block.lines.map((line, i) => (
                  <span key={i}>
                    {i > 0 && <br />}
                    {inline(line)}
                  </span>
                ))}
              </p>
            )
        }
      })}
    </div>
  )
}
