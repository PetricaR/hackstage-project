import React, { useId, useMemo, useRef, useState } from 'react';
import { Building2, FileText, Plus, Search, Server, Trash2, Wrench, X } from 'lucide-react';
import { ArtifactCard } from './ArtifactCard.jsx';
import { PropertyCard } from './PropertyCard.jsx';
import { Button, EmptyState, IconButton, cx } from './ui.jsx';

const TABS = [
  { id: 'listings', label: 'Proprietăți', icon: Building2 },
  { id: 'artifacts', label: 'Documente', icon: FileText },
  { id: 'tools', label: 'Unelte', icon: Wrench },
];

function McpServers({ servers, onAdd, onRemove }) {
  const [spec, setSpec] = useState('');
  const [pending, setPending] = useState(false);
  const [removing, setRemoving] = useState('');
  const [error, setError] = useState('');
  const inputId = useId();
  const errorId = useId();

  const submit = async (e) => {
    e.preventDefault();
    const value = spec.trim();
    if (!value) return;
    setPending(true);
    setError('');
    try {
      await onAdd(value);
      setSpec('');
    } catch (err) {
      setError(err?.message || 'Serverul MCP nu a putut fi adăugat.');
    } finally {
      setPending(false);
    }
  };

  const remove = async (name) => {
    setRemoving(name);
    setError('');
    try {
      await onRemove(name);
    } catch (err) {
      setError(err?.message || 'Serverul MCP nu a putut fi eliminat.');
    } finally {
      setRemoving('');
    }
  };

  return (
    <section className="rounded-2xl bg-surface-container p-4" aria-labelledby={`${inputId}-title`}>
      <div className="flex items-center gap-2">
        <Server aria-hidden="true" className="h-[18px] w-[18px] text-on-surface-variant" />
        <h3 id={`${inputId}-title`} className="text-title-sm text-on-surface">
          Servere MCP proprii
        </h3>
      </div>
      <p className="mt-1 text-body-sm text-on-surface-variant">
        Extinde agentul cu unelte externe. Format: <code className="font-mono">nume=https://server/mcp#token</code>
      </p>
      <form onSubmit={submit} className="mt-3 flex gap-2">
        <label htmlFor={inputId} className="sr-only">
          Specificație server MCP
        </label>
        <input
          id={inputId}
          type="text"
          value={spec}
          onChange={(e) => setSpec(e.target.value)}
          placeholder="nume=https://server/mcp"
          autoComplete="off"
          spellCheck={false}
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={error ? errorId : undefined}
          className={cx(
            'h-10 min-w-0 flex-1 rounded-lg border bg-surface px-3 font-mono text-body-md text-on-surface placeholder:text-on-surface-variant focus-visible:outline-offset-0',
            error ? 'border-error focus-visible:outline-error' : 'border-outline focus:border-primary'
          )}
        />
        <Button type="submit" variant="tonal" icon={Plus} disabled={pending || !spec.trim()} className="!px-4">
          {pending ? 'Se adaugă…' : 'Adaugă'}
        </Button>
      </form>
      {error && (
        <p id={errorId} role="alert" className="mt-2 text-body-sm text-error">
          {error}
        </p>
      )}
      {servers.length > 0 && (
        <ul role="list" className="mt-3 space-y-1">
          {servers.map((srv) => (
            <li key={srv.name} className="flex items-center gap-2 rounded-xl bg-surface px-3 py-2">
              <span className="min-w-0 flex-1">
                <span className="block truncate text-label-lg text-on-surface">{srv.name}</span>
                <span className="block truncate font-mono text-body-sm text-on-surface-variant">{srv.url}</span>
              </span>
              <IconButton
                size="sm"
                icon={Trash2}
                label={`Elimină serverul ${srv.name}`}
                disabled={removing === srv.name}
                onClick={() => remove(srv.name)}
              />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function ToolsPanel({ agentInfo, onAddMcp, onRemoveMcp }) {
  const [filter, setFilter] = useState('');
  const tools = useMemo(() => agentInfo?.tools || [], [agentInfo]);

  const grouped = useMemo(() => {
    const q = filter.trim().toLocaleLowerCase('ro-RO');
    const visible = q
      ? tools.filter((t) =>
          [t.label, t.name, t.category, t.desc].some((f) => (f || '').toLocaleLowerCase('ro-RO').includes(q))
        )
      : tools;
    const map = new Map();
    for (const tool of visible) {
      const cat = tool.category || 'Unelte agent';
      if (!map.has(cat)) map.set(cat, []);
      map.get(cat).push(tool);
    }
    return [...map.entries()];
  }, [tools, filter]);

  return (
    <div className="space-y-4">
      {agentInfo?.capabilities?.custom_mcp !== false && (
        <McpServers servers={agentInfo?.custom_mcp_servers || []} onAdd={onAddMcp} onRemove={onRemoveMcp} />
      )}

      <search className="block">
        <label className="relative block">
          <span className="sr-only">Filtrează uneltele</span>
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute left-3.5 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-on-surface-variant"
          />
          <input
            type="search"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder={`Caută în ${tools.length} unelte`}
            className="h-10 w-full rounded-full border border-transparent bg-surface-container-high pl-10 pr-4 text-body-md text-on-surface placeholder:text-on-surface-variant"
          />
        </label>
      </search>

      {!agentInfo ? (
        <div className="space-y-2" aria-hidden="true">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-16 animate-pulse rounded-xl bg-surface-container" />
          ))}
        </div>
      ) : grouped.length === 0 ? (
        <EmptyState icon={Wrench} title="Nicio unealtă găsită">
          Încearcă alt termen de căutare.
        </EmptyState>
      ) : (
        grouped.map(([category, catTools]) => (
          <section key={category}>
            <h3 className="px-1 pb-1.5 text-label-lg text-primary">
              {category} <span className="text-on-surface-variant">· {catTools.length}</span>
            </h3>
            <ul role="list" className="divide-y divide-outline-variant/60 overflow-hidden rounded-2xl border border-outline-variant/80">
              {catTools.map((tool) => (
                <li key={tool.name} className="px-3.5 py-2.5">
                  <p className="text-title-sm text-on-surface">{tool.label || tool.name}</p>
                  <p className="font-mono text-body-sm text-on-surface-variant">{tool.name}</p>
                  {tool.desc && <p className="mt-1 line-clamp-3 text-body-sm text-on-surface-variant">{tool.desc}</p>}
                </li>
              ))}
            </ul>
          </section>
        ))
      )}
    </div>
  );
}

/** Workspace side sheet: everything the agent produced in this conversation. */
export function InspectorDrawer({
  mode,
  open,
  onClose,
  activeTab,
  onTabChange,
  agentInfo,
  artifacts,
  listings,
  onAppraise,
  onAddMcp,
  onRemoveMcp,
}) {
  const isModal = mode === 'modal';
  const tabRefs = useRef({});
  const baseId = useId();

  if (!isModal && !open) return null;

  const counts = {
    listings: listings.length,
    artifacts: artifacts.length,
    tools: agentInfo?.tools?.length || 0,
  };

  const onTabKeyDown = (e) => {
    const idx = TABS.findIndex((t) => t.id === activeTab);
    let next = null;
    if (e.key === 'ArrowRight') next = TABS[(idx + 1) % TABS.length];
    else if (e.key === 'ArrowLeft') next = TABS[(idx - 1 + TABS.length) % TABS.length];
    else if (e.key === 'Home') next = TABS[0];
    else if (e.key === 'End') next = TABS[TABS.length - 1];
    if (!next) return;
    e.preventDefault();
    onTabChange(next.id);
    tabRefs.current[next.id]?.focus();
  };

  const Root = isModal ? 'div' : 'aside';

  return (
    <Root
      {...(isModal ? {} : { 'aria-label': 'Spațiu de lucru' })}
      className={cx(
        'flex h-full flex-col bg-surface-container-low',
        isModal ? 'w-full' : 'w-[23rem] shrink-0 border-l border-outline-variant/60'
      )}
    >
      <div className="flex h-16 shrink-0 items-center gap-2 pl-5 pr-2">
        <h2 className="flex-1 text-title-lg text-on-surface">Spațiu de lucru</h2>
        <IconButton icon={X} label="Închide spațiul de lucru" onClick={onClose} />
      </div>

      <div role="tablist" aria-label="Secțiuni spațiu de lucru" className="flex shrink-0 border-b border-outline-variant/80 px-2" onKeyDown={onTabKeyDown}>
        {TABS.map((tab) => {
          const selected = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              ref={(el) => {
                tabRefs.current[tab.id] = el;
              }}
              type="button"
              role="tab"
              id={`${baseId}-tab-${tab.id}`}
              aria-selected={selected}
              aria-controls={`${baseId}-panel`}
              tabIndex={selected ? 0 : -1}
              onClick={() => onTabChange(tab.id)}
              className={cx(
                'relative flex h-12 flex-1 items-center justify-center gap-1.5 rounded-t-lg px-2 text-label-lg transition-colors hover:bg-on-surface/8',
                selected ? 'text-primary' : 'text-on-surface-variant'
              )}
            >
              {tab.label}
              {counts[tab.id] > 0 && (
                <span
                  className={cx(
                    'min-w-5 rounded-full px-1.5 text-label-sm leading-5',
                    selected ? 'bg-primary text-on-primary' : 'bg-surface-container-highest text-on-surface-variant'
                  )}
                >
                  {counts[tab.id]}
                </span>
              )}
              {selected && (
                <span aria-hidden="true" className="absolute inset-x-4 bottom-0 rounded-t-full border-t-[3px] border-primary" />
              )}
            </button>
          );
        })}
      </div>

      <div
        id={`${baseId}-panel`}
        role="tabpanel"
        aria-labelledby={`${baseId}-tab-${activeTab}`}
        tabIndex={0}
        className="scroll-thin min-h-0 flex-1 overflow-y-auto p-4 focus-visible:outline-offset-[-2px]"
      >
        {activeTab === 'listings' &&
          (listings.length === 0 ? (
            <EmptyState icon={Building2} title="Nicio proprietate încă">
              Anunțurile găsite de agent în această conversație vor apărea aici.
            </EmptyState>
          ) : (
            <div className="space-y-3">
              {listings.map((item, idx) => (
                <PropertyCard
                  key={item.id || item.url || idx}
                  item={item}
                  onAppraise={onAppraise}
                  compact
                  headingLevel={3}
                />
              ))}
            </div>
          ))}

        {activeTab === 'artifacts' &&
          (artifacts.length === 0 ? (
            <EmptyState icon={FileText} title="Niciun document încă">
              Rapoartele PDF și documentele Word generate de agent vor apărea aici.
            </EmptyState>
          ) : (
            <div className="space-y-2">
              {artifacts.map((art, idx) => (
                <ArtifactCard key={art.url || idx} artifact={art} />
              ))}
            </div>
          ))}

        {activeTab === 'tools' && <ToolsPanel agentInfo={agentInfo} onAddMcp={onAddMcp} onRemoveMcp={onRemoveMcp} />}
      </div>
    </Root>
  );
}
