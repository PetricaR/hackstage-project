import React from 'react';
import { Monitor, Moon, Share2, Sun } from 'lucide-react';
import { AiMark, IconButton } from './ui.jsx';

const THEMES = {
  system: { icon: Monitor, label: 'Temă: sistem' },
  light: { icon: Sun, label: 'Temă: luminoasă' },
  dark: { icon: Moon, label: 'Temă: întunecată' },
};

/** Product bar across the chat and the graph. */
export function AppBar({ agentInfo, theme, onCycleTheme, onOpenGraph }) {
  const themeMeta = THEMES[theme] || THEMES.system;
  const graph = agentInfo?.graph;
  return (
    <header className="flex h-14 shrink-0 items-center gap-3 border-b border-outline-variant/60 bg-surface px-4">
      <AiMark className="h-6 w-6 shrink-0" />
      <div className="min-w-0">
        <p className="truncate text-title-md font-medium text-on-surface">WBT Influence Room</p>
        <p className="truncate text-body-sm text-on-surface-variant">
          {['Agent de influencer marketing', agentInfo?.model?.name].filter(Boolean).join(' · ')}
        </p>
      </div>
      {graph?.nodes ? (
        <span className="ml-2 hidden h-7 shrink-0 items-center rounded-full bg-success-container px-3 text-label-md text-on-success-container md:inline-flex">
          {graph.nodes} noduri · {graph.edges} relații · {graph.wbt_roster} talente WBT
        </span>
      ) : null}
      <span className="flex-1" />
      {onOpenGraph && <IconButton icon={Share2} label="Arată graful" onClick={onOpenGraph} />}
      <IconButton icon={themeMeta.icon} label={themeMeta.label} onClick={onCycleTheme} />
    </header>
  );
}
