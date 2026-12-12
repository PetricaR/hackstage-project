import React, { useEffect, useId, useRef, useState } from 'react';
import {
  Brain,
  Building2,
  Check,
  Compass,
  Euro,
  Plus,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Train,
  Trash2,
  X,
} from 'lucide-react';
import { addMemory, clearMemories, deleteMemory, fetchMemories } from '../lib/api.js';
import { initials } from '../lib/format.js';
import { POPULAR_CITIES, ZONES_BY_CITY } from '../lib/places.js';
import { closeTopLayer } from '../lib/topLayer.js';
import { Button, IconButton, cx } from './ui.jsx';

const ROOM_OPTIONS = [
  { value: 1, label: 'Garsonieră (1 cam)' },
  { value: 2, label: '2 camere' },
  { value: 3, label: '3 camere' },
  { value: 4, label: '4+ camere' },
];

const BUDGET_PRESETS = [
  { label: '≤ 95.000 €', value: 95000 },
  { label: '≤ 120.000 €', value: 120000 },
  { label: '≤ 145.000 €', value: 145000 },
  { label: '≤ 175.000 €', value: 175000 },
  { label: '≤ 220.000 €', value: 220000 },
  { label: '≤ 300.000 €', value: 300000 },
];

const SURFACE_PRESETS = [
  { label: '≥ 38 mp', value: 38 },
  { label: '≥ 52 mp', value: 52 },
  { label: '≥ 65 mp', value: 65 },
  { label: '≥ 80 mp', value: 80 },
  { label: '≥ 100 mp', value: 100 },
];

const COMPARTIMENTARE_OPTIONS = [
  { value: null, label: 'Oricare' },
  { value: 'decomandat', label: 'Decomandat' },
  { value: 'semidecomandat', label: 'Semidecomandat' },
  { value: 'nedecomandat', label: 'Nedecomandat' },
  { value: 'circular', label: 'Circular' },
];

const YEAR_PRESETS = [
  { label: 'Oricare', value: null, vechime: 'oricare' },
  { label: 'După 1977 (post-seism)', value: 1978, vechime: 'dupa_1977' },
  { label: 'După 1985', value: 1985, vechime: '1977_1990' },
  { label: 'După 1990', value: 1991, vechime: '1990_2000' },
  { label: 'După 2005', value: 2005, vechime: '2000_2015' },
  { label: 'Bloc nou (≥ 2018)', value: 2018, vechime: 'dupa_2015' },
];

const METRO_PRESETS = [
  { label: 'Oricare', value: null },
  { label: '≤ 300 m (~4 min)', value: 300 },
  { label: '≤ 500 m (~6 min)', value: 500 },
  { label: '≤ 800 m (~10 min)', value: 800 },
  { label: '≤ 1000 m (~12 min)', value: 1000 },
];

const QUICK_PROFILES = [
  {
    id: '2cam-metrou',
    label: '2 cam · ≤ 135k € · Metrou & >1977',
    patch: {
      camere: [2],
      pret_max_eur: 135000,
      suprafata_min_mp: 50,
      compartimentare: 'decomandat',
      exclude_parter: true,
      exclude_ultimul_etaj: true,
      an_constructie_min: 1978,
      vechime_imobil: 'dupa_1977',
      distanta_metrou_max_m: 600,
    },
  },
  {
    id: '3cam-familie',
    label: '3 cam · ≤ 190k € · Parcare & 2 băi',
    patch: {
      camere: [3],
      pret_max_eur: 190000,
      suprafata_min_mp: 70,
      compartimentare: 'decomandat',
      exclude_parter: true,
      an_constructie_min: 1982,
      dotari: ['parcare', '2_bai', 'lift', 'balcon'],
    },
  },
  {
    id: 'bloc-nou',
    label: 'Bloc Nou (≥ 2018) · Centrală proprie',
    patch: {
      an_constructie_min: 2018,
      vechime_imobil: 'dupa_2015',
      incalzire: ['centrala_proprie', 'incalzire_pardoseala'],
      dotari: ['lift', 'parcare', 'balcon'],
      exclude_parter: true,
    },
  },
  {
    id: 'investitie',
    label: 'Investiție / Închiriere · 1-2 cam · Metrou ≤ 400m',
    patch: {
      camere: [1, 2],
      pret_max_eur: 115000,
      distanta_metrou_max_m: 400,
      an_constructie_min: 1978,
      stare_interior: ['mobilat_utilat', 'renovat'],
    },
  },
];

const INCALZIRE_OPTIONS = [
  { value: 'centrala_proprie', label: 'Centrală proprie' },
  { value: 'incalzire_pardoseala', label: 'Încălzire în pardoseală' },
  { value: 'termoficare', label: 'Termoficare (RADET)' },
];

const DOTARI_OPTIONS = [
  { value: 'parcare', label: 'Loc parcare / Garaj' },
  { value: 'lift', label: 'Lift' },
  { value: 'balcon', label: 'Balcon / Terasă' },
  { value: '2_bai', label: '2+ Băi' },
  { value: 'boxa', label: 'Boxă subsol' },
  { value: 'aer_conditionat', label: 'Aer condiționat' },
];

const STARE_OPTIONS = [
  { value: 'mobilat_utilat', label: 'Mobilat & utilat' },
  { value: 'renovat', label: 'Renovat / Finisat modern' },
  { value: 'necesita_renovare', label: 'Necesită renovare (oportunitate)' },
];

const STADIU_OPTIONS = [
  { value: 'finalizat', label: 'Finalizat (intabulat)' },
  { value: 'in_constructie', label: 'În construcție' },
  { value: 'proiect', label: 'În stadiu de proiect' },
];

const VANZATOR_OPTIONS = [
  { value: 'oricare', label: 'Oricare' },
  { value: 'proprietar', label: 'Doar proprietari' },
  { value: 'dezvoltator', label: 'Dezvoltatori' },
  { value: 'agentie', label: 'Agenții' },
];

function Chip({ active, onClick, children, className }) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={cx(
        'inline-flex min-h-8 items-center gap-1.5 rounded-full border px-3 py-1 text-label-md font-medium transition-all duration-150 select-none',
        active
          ? 'border-primary/40 bg-secondary-container text-on-secondary-container shadow-sm'
          : 'border-outline-variant/80 bg-surface-container-low text-on-surface-variant hover:border-outline hover:bg-surface-container hover:text-on-surface',
        className
      )}
    >
      {active && <Check aria-hidden="true" className="h-3.5 w-3.5 shrink-0 text-primary" />}
      <span>{children}</span>
    </button>
  );
}

// Memory Bank topic labels (infra/setup_memory_bank.py) as the user reads them.
const MEMORY_TOPIC_LABELS = {
  criterii_cautare: 'Criterii de căutare',
  deal_breakers: 'Deal-breaker',
  proprietati_analizate: 'Apartament analizat',
  situatie_financiara: 'Finanțare',
  viata_si_locatie: 'Viață & locație',
  USER_PERSONAL_INFO: 'Despre tine',
  USER_PREFERENCES: 'Preferință',
  EXPLICIT_INSTRUCTIONS: 'Cerut explicit',
};

function formatMemoryDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString('ro-RO', { day: 'numeric', month: 'short', year: 'numeric' });
}

function toggleInArray(arr = [], item) {
  return arr.includes(item) ? arr.filter((x) => x !== item) : [...arr, item];
}

export function UserProfileModal({
  open,
  onClose,
  userId,
  agentInfo,
  profile,
  onSaveProfile,
  onResetProfile,
  onSaveAndSearch,
  onConnectDrive,
  onStartOnboarding,
}) {
  const dialogRef = useRef(null);
  const titleId = useId();
  const [activeTab, setActiveTab] = useState('filters'); // 'filters' | 'memory'
  const [draft, setDraft] = useState(() => profile || {});
  const [customZone, setCustomZone] = useState('');
  const [newMemoryText, setNewMemoryText] = useState('');
  const [saving, setSaving] = useState(false);
  const [memories, setMemories] = useState([]);
  const [memoryEnabled, setMemoryEnabled] = useState(true);
  const [memoryBusy, setMemoryBusy] = useState(false);
  const [memoryError, setMemoryError] = useState('');

  useEffect(() => {
    if (open && profile) {
      setDraft(profile);
    }
  }, [open, profile]);

  // Memories live in Vertex AI Memory Bank, not in the profile: read on every
  // open, since the bank keeps learning between them.
  useEffect(() => {
    if (!open) return undefined;
    let cancelled = false;
    setMemoryError('');
    fetchMemories(userId)
      .then((resp) => {
        if (cancelled) return;
        setMemoryEnabled(resp.enabled !== false);
        setMemories(resp.memories || []);
      })
      .catch((err) => {
        if (!cancelled) setMemoryError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [open, userId]);

  const runMemoryAction = async (action) => {
    setMemoryBusy(true);
    setMemoryError('');
    try {
      await action();
    } catch (err) {
      setMemoryError(err.message);
    } finally {
      setMemoryBusy(false);
    }
  };

  useEffect(() => {
    const d = dialogRef.current;
    if (!d) return;
    if (open && !d.open) {
      d.removeAttribute('data-closing');
      try {
        d.showModal();
      } catch {
        d.setAttribute('open', '');
      }
    } else if (!open && d.open) {
      closeTopLayer(d);
    }
  }, [open]);

  useEffect(() => {
    const d = dialogRef.current;
    if (!d) return undefined;
    const handleCancel = (e) => {
      e.preventDefault();
      onClose?.();
    };
    const handleClick = (e) => {
      if (e.target !== d) return;
      const r = d.getBoundingClientRect();
      const inside = r.top <= e.clientY && e.clientY <= r.bottom && r.left <= e.clientX && e.clientX <= r.right;
      if (!inside) onClose?.();
    };
    d.addEventListener('cancel', handleCancel);
    d.addEventListener('click', handleClick);
    return () => {
      d.removeEventListener('cancel', handleCancel);
      d.removeEventListener('click', handleClick);
    };
  }, [onClose]);

  const setField = (key, value) => {
    setDraft((prev) => ({ ...prev, [key]: value }));
  };

  const applyQuickPreset = (patch) => {
    setDraft((prev) => ({
      ...prev,
      ...patch,
      enabled: true,
    }));
  };

  const handleAddCustomZone = (e) => {
    e?.preventDefault();
    const z = customZone.trim();
    if (!z) return;
    const current = draft.zone_preferate || [];
    if (!current.includes(z)) {
      setField('zone_preferate', [...current, z]);
    }
    setCustomZone('');
  };

  const handleAddMemory = (e) => {
    e?.preventDefault();
    const txt = newMemoryText.trim();
    if (!txt || memoryBusy) return;
    runMemoryAction(async () => {
      const resp = await addMemory(txt, userId);
      setMemories(resp.memories || []);
      setNewMemoryText('');
    });
  };

  const handleRemoveMemory = (id) => {
    runMemoryAction(async () => {
      await deleteMemory(id, userId);
      setMemories((prev) => prev.filter((m) => m.id !== id));
    });
  };

  const handleClearMemories = () => {
    if (!window.confirm('Ștergi definitiv tot ce își amintește agentul despre tine?')) return;
    runMemoryAction(async () => {
      await clearMemories(userId);
      setMemories([]);
    });
  };

  const handleSave = async (andSearch = false) => {
    setSaving(true);
    try {
      const saved = await onSaveProfile?.(draft);
      if (andSearch) {
        onSaveAndSearch?.(saved || draft);
      } else {
        onClose?.();
      }
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    setSaving(true);
    try {
      const fresh = await onResetProfile?.();
      if (fresh) setDraft(fresh);
    } finally {
      setSaving(false);
    }
  };

  const name = agentInfo?.user?.name || agentInfo?.oauth?.account_name || 'Utilizator';
  const email = agentInfo?.user?.email || agentInfo?.oauth?.account_email || '';
  const picture = agentInfo?.user?.picture || agentInfo?.oauth?.account_picture || '';
  const driveConnected = Boolean(agentInfo?.oauth?.connected);
  const city = draft.oras || 'București';
  const cityZones = ZONES_BY_CITY[city] || ZONES_BY_CITY['București'];
  const selectedZones = draft.zone_preferate || [];
  const memoryList = memories;

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      className="md-dialog w-[min(46rem,95dvw)] max-w-[46rem] rounded-3xl border border-outline-variant/50 bg-surface p-0 text-on-surface shadow-elevation-3 backdrop:bg-scrim/50"
    >
      <div className="flex max-h-[88dvh] flex-col overflow-hidden">
        {/* Top Header: User Identity + Google Drive + Active Toggle */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-outline-variant/40 bg-surface-container-low px-5 py-4">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center overflow-hidden rounded-full bg-primary text-title-sm font-semibold text-on-primary">
              {picture ? (
                <img src={picture} alt="" referrerPolicy="no-referrer" className="h-full w-full object-cover" />
              ) : (
                initials(name || email || 'U')
              )}
            </span>
            <div className="min-w-0">
              <h2 id={titleId} className="truncate text-title-md font-semibold text-on-surface">
                {name}
              </h2>
              <p className="truncate text-body-sm text-on-surface-variant">
                {email || 'Profil Cumpărător & Configurare Căutare AI'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {onConnectDrive && (
              <button
                type="button"
                onClick={onConnectDrive}
                className={cx(
                  'inline-flex h-9 items-center gap-2 rounded-full border px-3.5 text-label-md font-medium transition-colors',
                  driveConnected
                    ? 'border-success/40 bg-success-container/50 text-on-success-container hover:bg-success-container/80'
                    : 'border-outline-variant bg-surface text-on-surface hover:border-primary/50 hover:bg-surface-container'
                )}
              >
                <span
                  className={cx('h-2 w-2 rounded-full', driveConnected ? 'bg-success' : 'bg-outline')}
                  aria-hidden="true"
                />
                <span>{driveConnected ? 'Google Drive conectat' : 'Conectează Google Drive'}</span>
              </button>
            )}

            <IconButton icon={X} label="Închide configurarea" onClick={onClose} />
          </div>
        </div>

        {/* Navigation Tabs + Context Toggle Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-outline-variant/40 bg-surface px-5 py-2.5">
          <div className="flex items-center gap-1 rounded-full bg-surface-container p-1" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'filters'}
              onClick={() => setActiveTab('filters')}
              className={cx(
                'inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-label-md font-medium transition-colors',
                activeTab === 'filters'
                  ? 'bg-primary text-on-primary shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              )}
            >
              <SlidersHorizontal aria-hidden="true" className="h-4 w-4" />
              <span>Filtre Imobiliare.ro</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === 'memory'}
              onClick={() => setActiveTab('memory')}
              className={cx(
                'inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-label-md font-medium transition-colors',
                activeTab === 'memory'
                  ? 'bg-primary text-on-primary shadow-sm'
                  : 'text-on-surface-variant hover:text-on-surface'
              )}
            >
              <Brain aria-hidden="true" className="h-4 w-4" />
              <span>Memory Bank AI</span>
              {memoryList.length > 0 && (
                <span
                  className={cx(
                    'rounded-full px-1.5 py-0.2 text-[11px] font-semibold',
                    activeTab === 'memory'
                      ? 'bg-on-primary/20 text-on-primary'
                      : 'bg-secondary-container text-on-secondary-container'
                  )}
                >
                  {memoryList.length}
                </span>
              )}
            </button>
          </div>

          <label className="inline-flex cursor-pointer select-none items-center gap-2 text-label-md text-on-surface">
            <input
              type="checkbox"
              checked={draft.enabled !== false}
              onChange={(e) => setField('enabled', e.target.checked)}
              className="h-4 w-4 rounded accent-primary"
            />
            <span>Aplică automat în conversațiile cu agentul</span>
          </label>
        </div>

        {/* Scrollable Content */}
        <div className="scroll-thin flex-1 space-y-6 overflow-y-auto px-5 py-5">
          {activeTab === 'filters' ? (
            <>
              {/* 1-Click Quick Templates */}
              <section className="rounded-2xl border border-outline-variant/50 bg-surface-container-low p-3.5">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 text-label-md font-semibold text-primary">
                    <Sparkles aria-hidden="true" className="h-4 w-4" />
                    <span>Preset-uri rapide (1-Click, fricțiune minimă)</span>
                  </span>
                  {onStartOnboarding && (
                    <Button variant="text" size="sm" icon={Compass} onClick={onStartOnboarding}>
                      Configurare ghidată
                    </Button>
                  )}
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {QUICK_PROFILES.map((preset) => (
                    <button
                      key={preset.id}
                      type="button"
                      onClick={() => applyQuickPreset(preset.patch)}
                      className="inline-flex items-center gap-1.5 rounded-full border border-primary/30 bg-surface px-3 py-1 text-label-sm font-medium text-on-surface transition-colors hover:border-primary hover:bg-primary/8"
                    >
                      <span>{preset.label}</span>
                    </button>
                  ))}
                </div>
              </section>

              {/* 1. Oraș & Cartiere / Zone */}
              <section className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <h3 className="flex items-center gap-2 text-title-sm font-medium text-on-surface">
                    <Compass aria-hidden="true" className="h-4 w-4 text-primary" />
                    <span>Oraș & Cartiere vizate (Imobiliare.ro)</span>
                  </h3>
                  {selectedZones.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setField('zone_preferate', [])}
                      className="text-label-sm text-primary hover:underline"
                    >
                      Deselectează zonele ({selectedZones.length})
                    </button>
                  )}
                </div>

                {/* City selector */}
                <div className="flex flex-wrap gap-1.5">
                  {POPULAR_CITIES.map((c) => (
                    <Chip key={c} active={city === c} onClick={() => setField('oras', c)}>
                      {c}
                    </Chip>
                  ))}
                </div>

                {/* Popular Neighborhoods for active city */}
                <div className="pt-1">
                  <p className="mb-1.5 text-body-sm text-on-surface-variant">
                    Alege rapid cartierele preferate din {city} (sau adaugă mai jos):
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {cityZones.map((z) => (
                      <Chip
                        key={z}
                        active={selectedZones.includes(z)}
                        onClick={() => setField('zone_preferate', toggleInArray(selectedZones, z))}
                      >
                        {z}
                      </Chip>
                    ))}
                    {selectedZones
                      .filter((z) => !cityZones.includes(z))
                      .map((z) => (
                        <Chip
                          key={z}
                          active
                          onClick={() => setField('zone_preferate', toggleInArray(selectedZones, z))}
                        >
                          {z}
                        </Chip>
                      ))}
                  </div>
                </div>

                {/* Custom zone input */}
                <div className="flex gap-2 pt-1">
                  <input
                    type="text"
                    value={customZone}
                    onChange={(e) => setCustomZone(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        handleAddCustomZone();
                      }
                    }}
                    placeholder="Adaugă alt cartier / punct de reper (ex: Herăstrău, Timpuri Noi)..."
                    className="h-9 flex-1 rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus:outline-none"
                  />
                  <Button variant="tonal" size="sm" icon={Plus} onClick={handleAddCustomZone}>
                    Adaugă
                  </Button>
                </div>
              </section>

              {/* 2. Camere & Compartimentare */}
              <section className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <h3 className="text-title-sm font-medium text-on-surface">Număr de camere</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {ROOM_OPTIONS.map((opt) => (
                      <Chip
                        key={opt.value}
                        active={(draft.camere || []).includes(opt.value)}
                        onClick={() => setField('camere', toggleInArray(draft.camere || [], opt.value))}
                      >
                        {opt.label}
                      </Chip>
                    ))}
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="text-title-sm font-medium text-on-surface">Compartimentare</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {COMPARTIMENTARE_OPTIONS.map((opt) => (
                      <Chip
                        key={String(opt.value)}
                        active={(draft.compartimentare || null) === opt.value}
                        onClick={() => setField('compartimentare', opt.value)}
                      >
                        {opt.label}
                      </Chip>
                    ))}
                  </div>
                </div>
              </section>

              {/* 3. Buget & Preț */}
              <section className="space-y-2.5">
                <h3 className="flex items-center gap-2 text-title-sm font-medium text-on-surface">
                  <Euro aria-hidden="true" className="h-4 w-4 text-primary" />
                  <span>Buget & Preț (€)</span>
                </h3>
                <div className="flex flex-wrap gap-1.5">
                  {BUDGET_PRESETS.map((b) => (
                    <Chip
                      key={b.value}
                      active={draft.pret_max_eur === b.value}
                      onClick={() =>
                        setField('pret_max_eur', draft.pret_max_eur === b.value ? null : b.value)
                      }
                    >
                      {b.label}
                    </Chip>
                  ))}
                  <Chip
                    active={Boolean(draft.comision_zero)}
                    onClick={() => setField('comision_zero', !draft.comision_zero)}
                  >
                    Comision 0% cumpărător
                  </Chip>
                </div>

                <div className="grid grid-cols-1 gap-2.5 pt-1 sm:grid-cols-3">
                  <label className="block">
                    <span className="mb-1 block text-label-sm text-on-surface-variant">Preț minim (€)</span>
                    <input
                      type="number"
                      min="0"
                      step="5000"
                      value={draft.pret_min_eur ?? ''}
                      onChange={(e) => setField('pret_min_eur', e.target.value ? Number(e.target.value) : null)}
                      placeholder="Ex: 80000"
                      className="h-9 w-full rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                  </label>
                  <label className="block">
                    <span className="mb-1 block text-label-sm text-on-surface-variant">Preț maxim (€)</span>
                    <input
                      type="number"
                      min="0"
                      step="5000"
                      value={draft.pret_max_eur ?? ''}
                      onChange={(e) => setField('pret_max_eur', e.target.value ? Number(e.target.value) : null)}
                      placeholder="Ex: 150000"
                      className="h-9 w-full rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                  </label>
                  <label className="block">
                    <span className="mb-1 block text-label-sm text-on-surface-variant">Preț max / mp util (€/mp)</span>
                    <input
                      type="number"
                      min="0"
                      step="50"
                      value={draft.pret_mp_max_eur ?? ''}
                      onChange={(e) => setField('pret_mp_max_eur', e.target.value ? Number(e.target.value) : null)}
                      placeholder="Ex: 2200"
                      className="h-9 w-full rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                  </label>
                </div>
              </section>

              {/* 4. Suprafață utilă & Etaj */}
              <section className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <h3 className="text-title-sm font-medium text-on-surface">Suprafață utilă (mp)</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {SURFACE_PRESETS.map((s) => (
                      <Chip
                        key={s.value}
                        active={draft.suprafata_min_mp === s.value}
                        onClick={() =>
                          setField('suprafata_min_mp', draft.suprafata_min_mp === s.value ? null : s.value)
                        }
                      >
                        {s.label}
                      </Chip>
                    ))}
                  </div>
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <input
                      type="number"
                      min="0"
                      value={draft.suprafata_min_mp ?? ''}
                      onChange={(e) => setField('suprafata_min_mp', e.target.value ? Number(e.target.value) : null)}
                      placeholder="Min mp (ex: 52)"
                      className="h-9 rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                    <input
                      type="number"
                      min="0"
                      value={draft.suprafata_max_mp ?? ''}
                      onChange={(e) => setField('suprafata_max_mp', e.target.value ? Number(e.target.value) : null)}
                      placeholder="Max mp (opțional)"
                      className="h-9 rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="text-title-sm font-medium text-on-surface">Etaj & Excluderi</h3>
                  <div className="flex flex-wrap gap-1.5">
                    <Chip
                      active={Boolean(draft.exclude_parter)}
                      onClick={() => setField('exclude_parter', !draft.exclude_parter)}
                    >
                      Fără Parter / Demisol
                    </Chip>
                    <Chip
                      active={Boolean(draft.exclude_ultimul_etaj)}
                      onClick={() => setField('exclude_ultimul_etaj', !draft.exclude_ultimul_etaj)}
                    >
                      Fără Ultimul Etaj
                    </Chip>
                  </div>
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <input
                      type="number"
                      min="0"
                      max="30"
                      value={draft.etaj_min ?? ''}
                      onChange={(e) => setField('etaj_min', e.target.value !== '' ? Number(e.target.value) : null)}
                      placeholder="Etaj min (ex: 1)"
                      className="h-9 rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                    <input
                      type="number"
                      min="0"
                      max="30"
                      value={draft.etaj_max ?? ''}
                      onChange={(e) => setField('etaj_max', e.target.value !== '' ? Number(e.target.value) : null)}
                      placeholder="Etaj max (ex: 8)"
                      className="h-9 rounded-xl border border-outline-variant bg-surface-container-lowest px-3 text-body-sm text-on-surface focus:border-primary focus:outline-none"
                    />
                  </div>
                </div>
              </section>

              {/* 5. An construcție / Vechime & Metrou */}
              <section className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <h3 className="flex items-center gap-2 text-title-sm font-medium text-on-surface">
                    <Building2 aria-hidden="true" className="h-4 w-4 text-primary" />
                    <span>An construcție & Siguranță seismică</span>
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {YEAR_PRESETS.map((y) => (
                      <Chip
                        key={String(y.value)}
                        active={(draft.an_constructie_min || null) === y.value}
                        onClick={() => {
                          setField('an_constructie_min', y.value);
                          setField('vechime_imobil', y.vechime);
                        }}
                      >
                        {y.label}
                      </Chip>
                    ))}
                    <Chip
                      active={draft.fara_risc_seismic !== false}
                      onClick={() => setField('fara_risc_seismic', draft.fara_risc_seismic === false)}
                    >
                      Fără risc seismic (RS I / II)
                    </Chip>
                  </div>
                </div>

                <div className="space-y-2">
                  <h3 className="flex items-center gap-2 text-title-sm font-medium text-on-surface">
                    <Train aria-hidden="true" className="h-4 w-4 text-primary" />
                    <span>Distanță maximă până la Metrou</span>
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {METRO_PRESETS.map((m) => (
                      <Chip
                        key={String(m.value)}
                        active={(draft.distanta_metrou_max_m || null) === m.value}
                        onClick={() => setField('distanta_metrou_max_m', m.value)}
                      >
                        {m.label}
                      </Chip>
                    ))}
                  </div>
                </div>
              </section>

              {/* 6. Dotări, Încălzire, Stare & Vânzător */}
              <section className="space-y-3 rounded-2xl border border-outline-variant/40 bg-surface-container-lowest p-4">
                <div className="space-y-1.5">
                  <span className="text-label-md font-medium text-on-surface">Dotări & Utilități căutate</span>
                  <div className="flex flex-wrap gap-1.5">
                    {DOTARI_OPTIONS.map((d) => (
                      <Chip
                        key={d.value}
                        active={(draft.dotari || []).includes(d.value)}
                        onClick={() => setField('dotari', toggleInArray(draft.dotari || [], d.value))}
                      >
                        {d.label}
                      </Chip>
                    ))}
                  </div>
                </div>

                <div className="grid gap-3 pt-1 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <span className="text-label-md font-medium text-on-surface">Încălzire</span>
                    <div className="flex flex-wrap gap-1.5">
                      {INCALZIRE_OPTIONS.map((inc) => (
                        <Chip
                          key={inc.value}
                          active={(draft.incalzire || []).includes(inc.value)}
                          onClick={() => setField('incalzire', toggleInArray(draft.incalzire || [], inc.value))}
                        >
                          {inc.label}
                        </Chip>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <span className="text-label-md font-medium text-on-surface">Stare interior</span>
                    <div className="flex flex-wrap gap-1.5">
                      {STARE_OPTIONS.map((st) => (
                        <Chip
                          key={st.value}
                          active={(draft.stare_interior || []).includes(st.value)}
                          onClick={() =>
                            setField('stare_interior', toggleInArray(draft.stare_interior || [], st.value))
                          }
                        >
                          {st.label}
                        </Chip>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="grid gap-3 pt-1 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <span className="text-label-md font-medium text-on-surface">Stadiu construcție</span>
                    <div className="flex flex-wrap gap-1.5">
                      {STADIU_OPTIONS.map((st) => (
                        <Chip
                          key={st.value}
                          active={(draft.stadiu_constructie || []).includes(st.value)}
                          onClick={() =>
                            setField('stadiu_constructie', toggleInArray(draft.stadiu_constructie || [], st.value))
                          }
                        >
                          {st.label}
                        </Chip>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <span className="text-label-md font-medium text-on-surface">Tip vânzător</span>
                    <div className="flex flex-wrap gap-1.5">
                      {VANZATOR_OPTIONS.map((v) => (
                        <Chip
                          key={v.value}
                          active={(draft.tip_vanzator || 'oricare') === v.value}
                          onClick={() => setField('tip_vanzator', v.value)}
                        >
                          {v.label}
                        </Chip>
                      ))}
                    </div>
                  </div>
                </div>
              </section>

              {/* 7. Note libere / Deal-breakers */}
              <section className="space-y-1.5">
                <label className="block">
                  <span className="mb-1 block text-title-sm font-medium text-on-surface">
                    Alte detalii sau deal-breakers (transmise direct agentului AI)
                  </span>
                  <textarea
                    rows={2}
                    value={draft.note_preferinte || ''}
                    onChange={(e) => setField('note_preferinte', e.target.value)}
                    placeholder="Ex: Vreau vedere liberă, orientare Sud/Est, aproape de parc pentru copil, exclus parter înalt sau blocuri fără anvelopare..."
                    className="w-full rounded-2xl border border-outline-variant bg-surface-container-lowest p-3 text-body-sm text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus:outline-none"
                  />
                </label>
              </section>
            </>
          ) : (
            /* TAB 2: MEMORY BANK & AUTO-LEARNING */
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-primary/30 bg-secondary-container/40 p-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 text-title-sm font-semibold text-on-surface">
                    <Brain aria-hidden="true" className="h-5 w-5 text-primary" />
                    <span>Auto-Learning în timp ce cauți</span>
                  </div>
                  <p className="max-w-xl text-body-sm text-on-surface-variant">
                    Când este activat, agentul își actualizează singur filtrele, iar Vertex AI Memory Bank reține din
                    conversații ce contează pentru căutare: criterii, deal-breakers, apartamente analizate, finanțare.
                    Memoriile noi apar la câteva minute după ce conversația se oprește.
                  </p>
                </div>
                <label className="inline-flex cursor-pointer select-none items-center gap-2 rounded-full bg-surface px-3.5 py-1.5 text-label-md font-medium shadow-sm">
                  <input
                    type="checkbox"
                    checked={draft.auto_learn !== false}
                    onChange={(e) => setField('auto_learn', e.target.checked)}
                    className="h-4 w-4 rounded accent-primary"
                  />
                  <span>{draft.auto_learn !== false ? 'Activ' : 'Oprit'}</span>
                </label>
              </div>

              {!memoryEnabled ? (
                <div className="rounded-2xl border border-dashed border-outline-variant p-6 text-center text-body-sm text-on-surface-variant">
                  Memory Bank nu este configurat pe acest server, așa că agentul nu reține nimic între conversații.
                </div>
              ) : (
                <>
                  {/* Add manual memory */}
                  <form onSubmit={handleAddMemory} className="flex gap-2">
                    <input
                      type="text"
                      value={newMemoryText}
                      onChange={(e) => setNewMemoryText(e.target.value)}
                      maxLength={1000}
                      placeholder="Adaugă ceva ce agentul trebuie să rețină (ex: vreau loc de parcare)..."
                      className="h-10 flex-1 rounded-xl border border-outline-variant bg-surface-container-lowest px-3.5 text-body-sm text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus:outline-none"
                    />
                    <Button type="submit" variant="tonal" icon={Plus} disabled={!newMemoryText.trim() || memoryBusy}>
                      {memoryBusy ? 'Se salvează…' : 'Memorează'}
                    </Button>
                  </form>

                  {memoryError && (
                    <p role="alert" className="rounded-xl bg-error/10 px-3.5 py-2 text-body-sm text-error">
                      {memoryError}
                    </p>
                  )}

                  {/* Memory items list */}
                  {memoryList.length === 0 ? (
                    <div className="rounded-2xl border border-dashed border-outline-variant p-8 text-center">
                      <Brain aria-hidden="true" className="mx-auto mb-2 h-8 w-8 text-on-surface-variant/60" />
                      <p className="text-title-sm text-on-surface">Memory Bank-ul este gol momentan</p>
                      <p className="mt-1 text-body-sm text-on-surface-variant">
                        Spune-i agentului ce cauți (ex: „3 camere în Tineretului sub 170.000€, fără parter”) și va
                        reține automat aici, după ce conversația se oprește câteva minute.
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-label-md font-medium text-on-surface-variant">
                          Ce își amintește agentul ({memoryList.length})
                        </span>
                        <button
                          type="button"
                          onClick={handleClearMemories}
                          disabled={memoryBusy}
                          className="text-label-sm text-error hover:underline disabled:opacity-50"
                        >
                          Șterge toată memoria
                        </button>
                      </div>
                      <ul className="space-y-2">
                        {memoryList.map((m) => (
                          <li
                            key={m.id}
                            className="flex items-start justify-between gap-3 rounded-2xl border border-outline-variant/60 bg-surface-container-low px-4 py-3"
                          >
                            <div className="min-w-0 flex-1 space-y-1">
                              <p className="text-body-md text-on-surface">{m.fact}</p>
                              <div className="flex flex-wrap items-center gap-2 text-label-sm text-on-surface-variant">
                                {(m.topics || []).map((t) => (
                                  <span key={t} className="rounded-full bg-surface-container-high px-2 py-0.5 font-medium">
                                    {MEMORY_TOPIC_LABELS[t] || t}
                                  </span>
                                ))}
                                {m.updated_at && <span>· {formatMemoryDate(m.updated_at)}</span>}
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => handleRemoveMemory(m.id)}
                              disabled={memoryBusy}
                              aria-label="Șterge memoria"
                              className="rounded-full p-1.5 text-on-surface-variant hover:bg-error/10 hover:text-error disabled:opacity-50"
                            >
                              <Trash2 aria-hidden="true" className="h-4 w-4" />
                            </button>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-outline-variant/40 bg-surface-container-low px-5 py-3.5">
          <Button variant="text" size="sm" icon={RotateCcw} onClick={handleReset} disabled={saving}>
            Resetează
          </Button>

          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outlined" onClick={() => handleSave(false)} disabled={saving}>
              Salvează profilul
            </Button>
            <Button
              variant="filled"
              icon={Search}
              onClick={() => handleSave(true)}
              disabled={saving}
            >
              Salvează și caută acum
            </Button>
          </div>
        </div>
      </div>
    </dialog>
  );
}
