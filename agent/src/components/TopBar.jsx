import React, { useEffect, useState } from 'react';
import { Menu, PanelRightClose, PanelRightOpen, SlidersHorizontal } from 'lucide-react';
import { initials } from '../lib/format.js';
import { AiMark, IconButton, cx } from './ui.jsx';

export function TopBar({
  sessionTitle,
  agentInfo,
  showNavButton,
  navOpen,
  onOpenNav,
  workspaceOpen,
  onToggleWorkspace,
  workspaceBadge,
  onConnectDrive,
  onOpenProfile,
  activeFilterCount = 0,
  workspace = true, // false on the public Studio: no Google Drive to connect
  showAccount = true,
}) {
  const modelName = agentInfo?.model?.name;
  const name = agentInfo?.user?.name || agentInfo?.oauth?.account_name || '';
  const picture = agentInfo?.user?.picture || agentInfo?.oauth?.account_picture || '';
  const email = agentInfo?.user?.email || agentInfo?.oauth?.account_email || '';
  // The public Studio has no Drive to connect: shown as settled, without its prompt.
  const driveConnected = !workspace || Boolean(agentInfo?.oauth?.connected);
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    setImgFailed(false);
  }, [picture]);

  const displayIdentity = name && email ? `${name} (${email})` : name || email;
  const filterNote = activeFilterCount > 0 ? ` · ${activeFilterCount} filtre active` : ' · Configurare profil căutare';
  const driveNote = !workspace ? '' : driveConnected ? ' · Google Drive conectat' : ' · Conectează Google Drive';
  const badgeTooltip = displayIdentity
    ? `${displayIdentity}${filterNote}${driveNote}`
    : driveConnected
      ? `Profil căutare${filterNote} · Google Drive conectat`
      : `Profil căutare${filterNote} · Conectează Google Drive`;

  return (
    <header className="flex h-16 shrink-0 items-center gap-1.5 border-b border-outline-variant/40 bg-surface/90 px-2 backdrop-blur-md sm:gap-2 sm:px-4">
      {showNavButton && (
        <IconButton icon={Menu} label="Deschide meniul" aria-expanded={navOpen} onClick={onOpenNav} />
      )}

      <div className="flex min-w-0 flex-1 items-center gap-2.5 pl-1">
        <span className="inline-flex items-center gap-2 whitespace-nowrap text-title-lg font-medium tracking-tight text-on-surface">
          <AiMark className="h-5 w-5 shrink-0" />
          <span>WBT Influence Room</span>
        </span>
        {modelName ? (
          <span
            className="hidden h-6 max-w-[13rem] shrink-0 items-center truncate whitespace-nowrap rounded-full border border-outline-variant/70 bg-surface-container-low px-2.5 text-label-sm font-medium text-on-surface-variant sm:inline-flex"
          >
            {modelName}
          </span>
        ) : (
          !agentInfo && <span className="hidden h-6 w-28 animate-pulse rounded-full bg-surface-container-high sm:inline-block" />
        )}
        {sessionTitle ? (
          <h1 className="sr-only min-w-0 truncate border-l border-outline-variant/70 pl-3 text-title-sm font-normal text-on-surface-variant md:not-sr-only md:block">
            {sessionTitle}
          </h1>
        ) : (
          <h1 className="sr-only">Conversație nouă</h1>
        )}
      </div>

      <IconButton
        icon={workspaceOpen ? PanelRightClose : PanelRightOpen}
        label={workspaceOpen ? 'Ascunde graful' : 'Arată graful'}
        aria-expanded={workspaceOpen}
        variant={workspaceOpen ? 'selected' : 'standard'}
        badge={!workspaceOpen ? workspaceBadge : 0}
        onClick={onToggleWorkspace}
      />

      {showAccount && (agentInfo || name || email || picture) && (
        <button
          type="button"
          onClick={onOpenProfile || onConnectDrive}
          className={cx(
            'relative ml-1 flex shrink-0 select-none items-center transition-all duration-200 ease-standard',
            driveConnected && activeFilterCount === 0
              ? 'h-9 w-9 justify-center rounded-full p-0.5 ring-1 ring-outline-variant/70 hover:ring-primary/60 hover:shadow-elevation-1'
              : 'h-9 gap-2 rounded-full border border-outline-variant/80 bg-surface-container-low p-1 text-label-md font-medium text-on-surface hover:border-primary/40 hover:bg-surface-container hover:shadow-elevation-1 sm:pr-3'
          )}
          data-tooltip={badgeTooltip}
          aria-label={displayIdentity ? `Cont: ${displayIdentity}` : 'Conectează Google Drive'}
        >
          <span
            className={cx(
              'relative flex shrink-0 items-center justify-center rounded-full bg-primary font-semibold text-on-primary',
              driveConnected && activeFilterCount === 0 ? 'h-8 w-8 text-label-md' : 'h-7 w-7 text-label-sm'
            )}
          >
            {picture && !imgFailed ? (
              <img
                src={picture}
                alt=""
                referrerPolicy="no-referrer"
                onError={() => setImgFailed(true)}
                className="h-full w-full rounded-full object-cover"
              />
            ) : (
              initials(name || email || 'G')
            )}
            {workspace && (
              <span
                aria-hidden="true"
                className={cx(
                  'absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full ring-2 ring-surface',
                  driveConnected ? 'bg-success' : 'bg-outline'
                )}
              />
            )}
          </span>
          {activeFilterCount > 0 ? (
            <span className="hidden items-center gap-1 whitespace-nowrap text-label-sm font-medium text-primary sm:inline-flex">
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span>Profil ({activeFilterCount})</span>
            </span>
          ) : (
            !driveConnected && (
              <span className="hidden whitespace-nowrap sm:inline">Conectează Google</span>
            )
          )}
        </button>
      )}
    </header>
  );
}

