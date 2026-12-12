import React, { useMemo, useState } from 'react';
import {
  Coins,
  ExternalLink,
  LogOut,
  Menu,
  Monitor,
  Moon,
  Pencil,
  Search,
  SquarePen,
  Sun,
  Trash2,
  X,
} from 'lucide-react';
import { groupSessionsByDate } from '../lib/format.js';
import { IconButton, OverflowMenu, Spinner, cx } from './ui.jsx';

const THEME_META = {
  system: { icon: Monitor, label: 'Temă: sistem' },
  light: { icon: Sun, label: 'Temă: luminoasă' },
  dark: { icon: Moon, label: 'Temă: întunecată' },
};

function NavRow({ icon: Icon, label, sublabel, trailing, collapsed, href, onClick, tone }) {
  const content = (
    <>
      <span className="relative flex h-6 w-6 shrink-0 items-center justify-center">
        <Icon aria-hidden="true" className="h-5 w-5" />
        {collapsed && tone && (
          <span
            className={cx(
              'absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full ring-2 ring-surface-container',
              tone === 'ok' ? 'bg-success' : 'bg-outline'
            )}
          />
        )}
      </span>
      {!collapsed && (
        <span className="min-w-0 flex-1 text-left">
          <span className="block truncate text-label-lg text-on-surface">{label}</span>
          {sublabel && <span className="block truncate text-body-sm text-on-surface-variant">{sublabel}</span>}
        </span>
      )}
      {!collapsed && trailing}
    </>
  );
  const className = cx(
    'flex w-full items-center gap-3 rounded-full text-on-surface-variant transition-colors duration-200 ease-standard hover:bg-on-surface/8',
    collapsed ? 'h-10 w-10 justify-center' : sublabel ? 'min-h-12 px-3 py-1.5' : 'h-10 px-3'
  );
  if (href) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className={className}
        data-tooltip={collapsed ? label : undefined}
        aria-label={collapsed ? label : undefined}
      >
        {content}
      </a>
    );
  }
  return (
    <button
      type="button"
      onClick={onClick}
      className={className}
      data-tooltip={collapsed ? [label, sublabel].filter(Boolean).join(' — ') : undefined}
      aria-label={collapsed ? [label, sublabel].filter(Boolean).join(' — ') : undefined}
    >
      {content}
    </button>
  );
}

export function creditsLabel(credits) {
  if (credits === null || credits === undefined) return 'Credite indisponibile';
  return credits === 1 ? '1 credit' : `${credits} credite`;
}

/** Public Studio: the free plan's messages today and the account's credits. */
function AccountSummary({ account, onBuyCredits }) {
  const limit = account.daily_limit || 0;
  const used = Math.min(account.messages_today || 0, limit || Infinity);
  const left = Math.max(0, limit - used);
  return (
    <section aria-label="Contul tău" className="mx-3 mb-2 rounded-2xl bg-surface-container-high p-3">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-label-lg text-on-surface">Plan gratuit</span>
        <span className="text-body-sm text-on-surface-variant">{creditsLabel(account.credits)}</span>
      </div>
      {limit > 0 && (
        <>
          <div
            role="meter"
            aria-label="Mesaje folosite azi"
            aria-valuemin={0}
            aria-valuemax={limit}
            aria-valuenow={used}
            aria-valuetext={`${used} din ${limit}`}
            className="mt-2 h-1.5 overflow-hidden rounded-full bg-on-surface/12"
          >
            <div
              className={cx('h-full rounded-full', left === 0 ? 'bg-error' : 'bg-primary')}
              style={{ width: `${(used / limit) * 100}%` }}
            />
          </div>
          <p className="mt-1.5 text-body-sm text-on-surface-variant">
            {left === 0 ? 'Ai folosit mesajele de azi' : `${left} din ${limit} mesaje rămase azi`}
          </p>
        </>
      )}
      {account.can_buy ? (
        <button
          type="button"
          onClick={onBuyCredits}
          className="mt-2.5 inline-flex h-9 w-full items-center justify-center gap-2 rounded-full bg-secondary-container text-label-lg text-on-secondary-container transition-shadow hover:shadow-elevation-1"
        >
          <Coins aria-hidden="true" className="h-4 w-4" />
          Cumpără credite
        </button>
      ) : (
        <p className="mt-1.5 text-body-sm text-on-surface-variant">
          1 credit = evaluarea completă și raportul PDF ale unui anunț. Pachetele de credite vin în curând.
        </p>
      )}
    </section>
  );
}

function SessionItem({ sess, active, streaming, onSelect, onRename, onDelete }) {
  const title = sess.title || 'Conversație nouă';
  return (
    <li>
      <div
        className={cx(
          'group relative flex items-center rounded-full transition-colors duration-200 ease-standard',
          active
            ? 'bg-secondary-container text-on-secondary-container forced-colors:outline forced-colors:outline-2 forced-colors:-outline-offset-2'
            : 'text-on-surface hover:bg-on-surface/8'
        )}
      >
        <button
          type="button"
          onClick={() => onSelect(sess.session_id)}
          aria-current={active ? 'page' : undefined}
          aria-label={streaming ? `Agentul lucrează: ${title}` : undefined}
          data-tooltip={sess.preview ? `${title}\n\n${sess.preview}` : title}
          className={cx(
            'flex h-10 min-w-0 flex-1 items-center gap-2 rounded-full pl-4 text-left text-body-md',
            active ? 'pr-11' : 'pr-3 group-hover:pr-11 group-focus-within:pr-11 [@media(hover:none)]:pr-11'
          )}
        >
          {streaming && (
            <>
              <Spinner className="h-3.5 w-3.5 text-primary" />
              <span className="sr-only">Agentul lucrează: </span>
            </>
          )}
          <span className={cx('truncate', active && 'font-medium')}>{title}</span>
        </button>
        <div
          className={cx(
            'absolute right-1 flex items-center transition-opacity has-[[aria-expanded=true]]:opacity-100',
            active
              ? 'opacity-100'
              : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 [@media(hover:none)]:opacity-100'
          )}
        >
          <OverflowMenu
            label={`Opțiuni pentru „${title}”`}
            items={[
              { label: 'Redenumește', icon: Pencil, onSelect: () => onRename(sess) },
              { label: 'Șterge', icon: Trash2, danger: true, onSelect: () => onDelete(sess) },
            ]}
          />
        </div>
      </div>
    </li>
  );
}

export function Sidebar({
  mode,
  collapsed,
  onToggleCollapsed,
  onClose,
  sessions,
  activeSessionId,
  streamingSessionId,
  newChatDisabled,
  onSelectSession,
  onNewSession,
  onRenameSession,
  onDeleteSession,
  agentInfo,
  theme,
  onCycleTheme,
  onBuyCredits,
  onSignOut,
}) {
  const [query, setQuery] = useState('');
  const isModal = mode === 'modal';
  const rail = !isModal && collapsed;

  const groups = useMemo(() => {
    const q = query.trim().toLocaleLowerCase('ro-RO');
    // Sessions that never got a reply (failed first turn, or created empty by
    // older builds) are hidden unless they are the one on screen.
    const visible = (sessions || []).filter(
      (s) => s.message_count !== 0 || s.session_id === activeSessionId || s.session_id === streamingSessionId
    );
    const filtered = q
      ? visible.filter((s) => `${s.title || ''} ${s.preview || ''}`.toLocaleLowerCase('ro-RO').includes(q))
      : visible;
    return groupSessionsByDate(filtered);
  }, [sessions, query, activeSessionId, streamingSessionId]);

  const platformUrl = agentInfo?.links?.web_platform_url;
  const account = agentInfo?.account || null; // public Studio only
  const themeMeta = THEME_META[theme] || THEME_META.system;

  const handleSelect = (sid) => {
    onSelectSession(sid);
    if (isModal) onClose();
  };
  const handleNew = () => {
    onNewSession();
    if (isModal) onClose();
  };

  const Root = isModal ? 'div' : 'aside';

  return (
    <Root
      {...(isModal ? {} : { 'aria-label': 'Navigare' })}
      className={cx(
        'flex h-full shrink-0 flex-col bg-surface-container',
        isModal
          ? 'w-full'
          : cx('border-r border-outline-variant/50 transition-[width] duration-200 ease-standard', rail ? 'w-[4.5rem]' : 'w-[17.5rem]')
      )}
    >
      <div className={cx('flex items-center gap-1 pb-2 pt-3', rail ? 'justify-center px-2' : 'px-3')}>
        {isModal ? (
          <IconButton icon={X} label="Închide meniul" onClick={onClose} />
        ) : (
          <IconButton
            icon={Menu}
            label={rail ? 'Extinde meniul' : 'Restrânge meniul'}
            aria-expanded={!rail}
            onClick={onToggleCollapsed}
          />
        )}
      </div>

      <div className={cx('pb-2', rail ? 'flex justify-center px-2' : 'px-3')}>
        {rail ? (
          <IconButton icon={SquarePen} label="Conversație nouă" onClick={handleNew} softDisabled={newChatDisabled} />
        ) : (
          <button
            type="button"
            onClick={newChatDisabled ? undefined : handleNew}
            aria-disabled={newChatDisabled ? 'true' : undefined}
            className="inline-flex h-10 w-full items-center gap-3 rounded-full border border-outline-variant/60 bg-surface-container-high px-4 text-label-lg font-medium text-on-surface transition-all duration-200 ease-standard hover:border-outline hover:bg-surface-container-highest hover:shadow-elevation-1 aria-disabled:cursor-default aria-disabled:border-transparent aria-disabled:bg-surface-container-high/60 aria-disabled:text-on-surface/38 aria-disabled:shadow-none"
          >
            <SquarePen aria-hidden="true" className="h-[18px] w-[18px] text-primary" />
            Conversație nouă
          </button>
        )}
      </div>

      {!rail && (
        <>
          <search className="block px-3 pb-1 pt-2">
            <label className="relative block">
              <span className="sr-only">Caută în conversații</span>
              <Search
                aria-hidden="true"
                className="pointer-events-none absolute left-3.5 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-on-surface-variant"
              />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Caută în conversații"
                className="h-10 w-full rounded-full border border-outline-variant/50 bg-surface-container-high pl-10 pr-4 text-body-md text-on-surface placeholder:text-on-surface-variant transition-colors focus:border-primary/50 focus:bg-surface-container-highest focus:outline-none"
              />
            </label>
          </search>

          <nav aria-labelledby="recent-heading" className="scroll-thin min-h-0 flex-1 overflow-y-auto px-3 pb-3">
            <h2 id="recent-heading" className="sr-only">
              Conversații recente
            </h2>
            {groups.length === 0 ? (
              <p className="px-4 py-6 text-body-md text-on-surface-variant">
                {query ? 'Nicio conversație nu corespunde căutării.' : 'Conversațiile tale vor apărea aici.'}
              </p>
            ) : (
              groups.map((group) => (
                <div key={group.label} className="mt-3 first:mt-1">
                  <h3 className="px-4 pb-1 text-label-md text-on-surface-variant">{group.label}</h3>
                  <ul className="space-y-0.5">
                    {group.items.map((sess) => (
                      <SessionItem
                        key={sess.session_id}
                        sess={sess}
                        active={sess.session_id === activeSessionId}
                        streaming={sess.session_id === streamingSessionId}
                        onSelect={handleSelect}
                        onRename={onRenameSession}
                        onDelete={onDeleteSession}
                      />
                    ))}
                  </ul>
                </div>
              ))
            )}
          </nav>
        </>
      )}

      {rail && <div className="flex-1" />}

      {account && !rail && <AccountSummary account={account} onBuyCredits={onBuyCredits} />}

      <div className={cx('space-y-0.5 border-t border-outline-variant/60 py-2', rail ? 'flex flex-col items-center px-2' : 'px-3')}>
        {account?.can_buy && rail && (
          <NavRow icon={Coins} label="Cumpără credite" sublabel={creditsLabel(account.credits)} collapsed onClick={onBuyCredits} />
        )}
        <NavRow icon={themeMeta.icon} label={themeMeta.label} collapsed={rail} onClick={onCycleTheme} />
        {platformUrl && (
          <NavRow
            icon={ExternalLink}
            label="Platforma de evaluări"
            collapsed={rail}
            href={platformUrl}
          />
        )}
        {account && <NavRow icon={LogOut} label="Ieși din cont" collapsed={rail} onClick={onSignOut} />}
      </div>
    </Root>
  );
}
