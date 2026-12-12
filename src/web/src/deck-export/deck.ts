/**
 * The deck model, as the Voice-to-Whiteboard studio defines it (studio/src/engine/deck.ts), types only.
 *
 * The studio's deck.ts also builds decks from dashboards and SQL; here the backend builds the deck from
 * the campaign's facts ledger (wbt_agent/exports.py), so only the shape is kept. deckLayout.ts, pptx.ts,
 * googleSlidesApi.ts and googleSlides.ts are copied from the studio unchanged except for import paths
 * and the WBT theme.
 */

export const DECK_THEMES = ['wbt', 'midnight', 'graphite', 'forest', 'ocean', 'terracotta', 'berry'] as const;
export type DeckThemeName = (typeof DECK_THEMES)[number];

export const DECK_THEME_LABELS: Record<DeckThemeName, string> = {
  wbt: 'WBT',
  midnight: 'Midnight',
  graphite: 'Graphite',
  forest: 'Forest',
  ocean: 'Ocean',
  terracotta: 'Terracotta',
  berry: 'Berry',
};

export const SLIDE_LAYOUTS = ['title', 'section', 'kpis', 'chart', 'points', 'flow', 'table', 'statement', 'closing'] as const;
export type SlideLayout = (typeof SLIDE_LAYOUTS)[number];

export const DECK_CHART_TYPES = ['column', 'bar', 'stacked_column', 'line', 'area', 'donut'] as const;
export type DeckChartType = (typeof DECK_CHART_TYPES)[number];

export type Trend = 'up' | 'down' | 'flat';

/** How values are shown, e.g. "number", "percent" (the studio's ValueFormat). */
export type ValueFormat = string;

export interface DeckMetric {
  label: string;
  /** The figure as shown, already formatted. */
  value: string;
  delta?: string;
  trend?: Trend;
  note?: string;
}

export interface DeckPoint {
  title: string;
  text?: string;
}

export interface DeckSeries {
  name: string;
  values: number[];
}

export interface DeckChart {
  type: DeckChartType;
  categories: string[];
  series: DeckSeries[];
  format?: ValueFormat;
  unit?: string;
  highlight?: number;
}

export interface Slide {
  id: string;
  layout: SlideLayout;
  title: string;
  subtitle?: string;
  kicker?: string;
  notes?: string;
  source?: string;
  metrics?: DeckMetric[];
  chart?: DeckChart;
  points?: DeckPoint[];
  columns?: string[];
  rows?: string[][];
  takeaways?: string[];
  /** Studio field (dashboard widget); unused here, read by deckLayout's placeholder text. */
  widgetId?: string;
}

export interface DeckSpec {
  title: string;
  subtitle?: string;
  theme: DeckThemeName;
  author?: string;
  date?: string;
  slides: Slide[];
}
