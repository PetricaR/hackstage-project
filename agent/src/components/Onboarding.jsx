import React, { useEffect, useId, useRef, useState } from 'react';
import {
  ArrowDownToLine,
  ArrowLeft,
  ArrowRight,
  ArrowUpFromLine,
  BadgePercent,
  Briefcase,
  Building2,
  Car,
  Check,
  Flame,
  Handshake,
  KeyRound,
  LayoutGrid,
  Maximize2,
  Plus,
  RotateCcw,
  Search,
  ShieldCheck,
  Sparkles,
  TrainFront,
  TrendingUp,
} from 'lucide-react';
import { firstName, formatEur } from '../lib/format.js';
import {
  BUDGET_MAX,
  BUDGET_MIN,
  BUDGET_STEP,
  DEFAULT_BUDGET,
  FINANTARE,
  ORIZONT,
  PERSONAS,
  QUESTION_COUNT,
  ROOMS,
  STEPS,
  buildOnboardingPatch,
  clampBudget,
  firstSearchPrompt,
  initialDraft,
  mustsFor,
  stepAnswered,
  summaryTags,
} from '../lib/onboarding.js';
import { POPULAR_CITIES, ZONES_BY_CITY, ZONE_NEIGHBORS } from '../lib/places.js';
import { Button, IconButton, Spinner, cx } from './ui.jsx';

const OTHER_CITY = '__other';

const PERSONA_LOOK = {
  prima_locuinta: { icon: KeyRound, tone: 'bg-[#D3E3FD] text-[#0842A0] dark:bg-[#0842A0] dark:text-[#D3E3FD]' },
  mai_mare: { icon: Maximize2, tone: 'bg-[#C4EED0] text-[#0F5223] dark:bg-[#0F5223] dark:text-[#C4EED0]' },
  investitie: { icon: TrendingUp, tone: 'bg-[#FFDF99] text-[#5C3F00] dark:bg-[#5C3F00] dark:text-[#FFDF99]' },
  profesionist: { icon: Briefcase, tone: 'bg-[#EADDFF] text-[#4F378B] dark:bg-[#4F378B] dark:text-[#EADDFF]' },
};

const MUST_ICONS = {
  seismic: ShieldCheck,
  metrou: TrainFront,
  parter: ArrowUpFromLine,
  ultimul: ArrowDownToLine,
  nou: Building2,
  decomandat: LayoutGrid,
  parcare: Car,
  centrala: Flame,
  proprietar: Handshake,
  comision: BadgePercent,
};

const COPY = {
  persona: { title: 'Ce te aduce aici?', lead: 'Alege ce ți se potrivește. Agentul își adaptează sfaturile după asta.' },
  location: { title: 'Unde vrei să locuiești?', lead: 'Alege orașul, apoi zonele care-ți plac. Îți sugerăm și zonele vecine.' },
  budget: { title: 'Cât de mare și cât costă?', lead: 'Un ordin de mărime e suficient. Poți schimba oricând.' },
  musts: { title: 'Ce nu negociezi?', lead: 'Alege oricâte. Le aplicăm automat la fiecare căutare.' },
  finance: { title: 'Cum și când cumperi?', lead: 'Opțional. Ne ajută să-ți arătăm costurile reale, nu doar prețul.' },
};

const toggle = (list, value) => (list.includes(value) ? list.filter((x) => x !== value) : [...list, value]);

/** The zones offered for a city: its usual ones, then any already picked that are not among them. */
function zonesFor(city, picked) {
  const base = ZONES_BY_CITY[city] || [];
  return [...base, ...picked.filter((z) => !base.includes(z))];
}

/** A pill-shaped single choice on a native radio input, so arrow keys move between options. */
function RadioPill({ name, value, checked, onChange, children }) {
  return (
    <label
      className={cx(
        'relative inline-flex min-h-12 cursor-pointer select-none items-center gap-2 rounded-full border px-5 text-label-lg transition-[background-color,border-color,color] duration-200 ease-standard',
        'has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary',
        checked
          ? 'border-primary/50 bg-secondary-container text-on-secondary-container'
          : 'border-outline-variant bg-surface-container-low text-on-surface hover:border-outline hover:bg-surface-container'
      )}
    >
      <input type="radio" name={name} value={value} checked={checked} onChange={onChange} className="sr-only" />
      {children}
      {checked && <Check aria-hidden="true" className="h-4 w-4 text-primary" />}
    </label>
  );
}

function TogglePill({ pressed, onClick, icon: Icon, children }) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={onClick}
      className={cx(
        'inline-flex min-h-12 items-center gap-2 rounded-full border px-4 text-label-lg transition-[background-color,border-color,color,transform] duration-200 ease-standard active:scale-[0.97]',
        pressed
          ? 'border-primary/50 bg-secondary-container text-on-secondary-container'
          : 'border-outline-variant bg-surface-container-low text-on-surface hover:border-outline hover:bg-surface-container'
      )}
    >
      {Icon && <Icon aria-hidden="true" className={cx('h-[18px] w-[18px]', pressed ? 'text-primary' : 'text-on-surface-variant')} />}
      {children}
      {pressed && <Check aria-hidden="true" className="h-4 w-4 text-primary" />}
    </button>
  );
}

function SectionLabel({ id, children }) {
  return (
    <h2 id={id} className="mb-3 text-title-md text-on-surface">
      {children}
    </h2>
  );
}

/**
 * The guided setup a client sees on their first visit: five short questions,
 * one per screen, that fill the search profile, then a first search. Every
 * step can be skipped, and "Mai târziu" leaves it for good (the profile keeps
 * the same settings).
 */
export function Onboarding({ userName, profile, onSave, onFinish, onSkip }) {
  const [step, setStep] = useState(0);
  const [draft, setDraft] = useState(() => initialDraft(profile));
  const [cityChoice, setCityChoice] = useState(() =>
    !draft.oras || POPULAR_CITIES.includes(draft.oras) ? draft.oras || 'București' : OTHER_CITY
  );
  const [shownZones, setShownZones] = useState(() => zonesFor(draft.oras, draft.zones));
  const [customZone, setCustomZone] = useState('');
  const [save, setSave] = useState({ state: 'idle', error: '' }); // idle | saving | saved | error
  const headingRef = useRef(null);
  const ids = useId();
  const stepName = STEPS[step];
  const done = stepName === 'done';
  const name = firstName(userName);

  useEffect(() => {
    headingRef.current?.focus({ preventScroll: true });
  }, [step]);

  const update = (patch) => setDraft((d) => ({ ...d, ...patch }));

  const pickCity = (choice) => {
    setCityChoice(choice);
    const city = choice === OTHER_CITY ? '' : choice;
    if (city === draft.oras) return;
    update({ oras: city, zones: [] });
    setShownZones(zonesFor(city, []));
  };

  // Picking a zone brings its neighbours in right after it, the way picking
  // an artist brings related ones; un-picking leaves them where they are.
  const toggleZone = (zone) => {
    const picking = !draft.zones.includes(zone);
    update({ zones: toggle(draft.zones, zone) });
    if (!picking) return;
    const fresh = (ZONE_NEIGHBORS[zone] || []).filter((z) => !shownZones.includes(z));
    if (fresh.length) {
      const at = shownZones.indexOf(zone) + 1;
      setShownZones([...shownZones.slice(0, at), ...fresh, ...shownZones.slice(at)]);
    }
  };

  const addCustomZone = (e) => {
    e.preventDefault();
    const zone = customZone.trim();
    if (!zone) return;
    if (!shownZones.includes(zone)) setShownZones([...shownZones, zone]);
    if (!draft.zones.includes(zone)) update({ zones: [...draft.zones, zone] });
    setCustomZone('');
  };

  const runSave = async () => {
    setSave({ state: 'saving', error: '' });
    try {
      await onSave(buildOnboardingPatch(draft, profile));
      setSave({ state: 'saved', error: '' });
    } catch (err) {
      setSave({ state: 'error', error: err?.message || 'Nu am putut salva profilul.' });
    }
  };

  const next = () => {
    const to = step + 1;
    setStep(to);
    if (STEPS[to] === 'done') runSave();
  };

  const back = () => setStep((s) => Math.max(0, s - 1));

  const sliderValue = clampBudget(draft.budget ?? DEFAULT_BUDGET);

  let body;
  if (stepName === 'persona') {
    body = (
      <fieldset>
        <legend className="sr-only">{COPY.persona.title}</legend>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          {PERSONAS.map((p) => {
            const { icon: Icon, tone } = PERSONA_LOOK[p.value];
            const checked = draft.persona === p.value;
            return (
              <label
                key={p.value}
                className={cx(
                  'relative flex cursor-pointer select-none items-center gap-4 rounded-3xl border-2 p-4 transition-[background-color,border-color,transform] duration-200 ease-standard active:scale-[0.98] sm:min-h-[8.5rem] sm:flex-col sm:items-stretch sm:justify-between sm:gap-5 sm:p-5',
                  'has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-primary',
                  checked
                    ? 'border-primary bg-primary-container text-on-primary-container'
                    : 'border-transparent bg-surface-container text-on-surface hover:bg-surface-container-high'
                )}
              >
                <input
                  type="radio"
                  name={`${ids}-persona`}
                  value={p.value}
                  checked={checked}
                  onChange={() => update({ persona: p.value })}
                  className="sr-only"
                />
                <span className={cx('flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl', tone)}>
                  <Icon aria-hidden="true" className="h-6 w-6" />
                </span>
                <span
                  aria-hidden="true"
                  className={cx(
                    'absolute right-4 top-4 flex h-7 w-7 items-center justify-center rounded-full transition-[opacity,transform] duration-200 sm:right-5 sm:top-5',
                    checked ? 'scale-100 bg-primary text-on-primary opacity-100' : 'scale-75 opacity-0'
                  )}
                >
                  <Check className="h-4 w-4" />
                </span>
                <span className="min-w-0 pr-8 sm:pr-0">
                  <span className="block text-title-md font-medium sm:text-title-lg">{p.title}</span>
                  <span className={cx('mt-1 block text-body-md', checked ? 'opacity-80' : 'text-on-surface-variant')}>
                    {p.desc}
                  </span>
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
    );
  } else if (stepName === 'location') {
    body = (
      <div className="space-y-8">
        <fieldset>
          <legend className="mb-3 text-title-md text-on-surface">Orașul</legend>
          <div className="flex flex-wrap gap-2">
            {POPULAR_CITIES.map((c) => (
              <RadioPill key={c} name={`${ids}-city`} value={c} checked={cityChoice === c} onChange={() => pickCity(c)}>
                {c}
              </RadioPill>
            ))}
            <RadioPill
              name={`${ids}-city`}
              value={OTHER_CITY}
              checked={cityChoice === OTHER_CITY}
              onChange={() => pickCity(OTHER_CITY)}
            >
              Alt oraș
            </RadioPill>
          </div>
          {cityChoice === OTHER_CITY && (
            <label className="mt-3 block max-w-sm">
              <span className="sr-only">Numele orașului</span>
              <input
                autoFocus
                value={draft.oras}
                onChange={(e) => update({ oras: e.target.value })}
                placeholder="ex. Sibiu, Oradea, Craiova"
                autoComplete="address-level2"
                className="h-12 w-full rounded-full border border-outline bg-transparent px-5 text-body-lg text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus-visible:outline-offset-0"
              />
            </label>
          )}
        </fieldset>

        <section aria-labelledby={`${ids}-zones`}>
          <SectionLabel id={`${ids}-zones`}>Zonele care-ți plac</SectionLabel>
          {shownZones.length > 0 && (
            <ul
              role="list"
              className="grid grid-cols-[repeat(auto-fill,minmax(6.25rem,1fr))] justify-items-center gap-2.5 sm:grid-cols-[repeat(auto-fill,minmax(7rem,1fr))] sm:gap-3"
            >
              {shownZones.map((z) => {
                const on = draft.zones.includes(z);
                return (
                  <li key={z} className="ob-bubble">
                    <button
                      type="button"
                      aria-pressed={on}
                      onClick={() => toggleZone(z)}
                      className={cx(
                        'relative flex h-[6.25rem] w-[6.25rem] items-center justify-center rounded-full p-2.5 text-center leading-tight transition-[background-color,color,box-shadow,transform] duration-200 ease-standard active:scale-95 sm:h-28 sm:w-28',
                        z.length > 12 ? 'text-label-md' : 'text-label-lg',
                        on
                          ? 'scale-105 bg-primary text-on-primary shadow-elevation-2'
                          : 'bg-surface-container-high text-on-surface hover:bg-surface-container-highest'
                      )}
                    >
                      <span className="[overflow-wrap:anywhere]">{z}</span>
                      {on && (
                        <span
                          aria-hidden="true"
                          className="absolute -right-0.5 -top-0.5 flex h-7 w-7 items-center justify-center rounded-full bg-surface text-primary shadow-elevation-1"
                        >
                          <Check className="h-4 w-4" />
                        </span>
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
          <form onSubmit={addCustomZone} className="mt-4 flex max-w-md gap-2">
            <label className="min-w-0 flex-1">
              <span className="sr-only">Adaugă altă zonă</span>
              <input
                value={customZone}
                onChange={(e) => setCustomZone(e.target.value)}
                placeholder={shownZones.length ? 'Altă zonă sau stradă' : 'Zona sau cartierul'}
                className="h-12 w-full rounded-full border border-outline-variant bg-transparent px-5 text-body-lg text-on-surface placeholder:text-on-surface-variant/70 focus:border-primary focus-visible:outline-offset-0"
              />
            </label>
            <Button type="submit" variant="tonal" icon={Plus} className="h-12" disabled={!customZone.trim()}>
              Adaugă
            </Button>
          </form>
        </section>
      </div>
    );
  } else if (stepName === 'budget') {
    const noBudget = draft.budget === null;
    body = (
      <div className="space-y-10">
        <section aria-labelledby={`${ids}-rooms`}>
          <SectionLabel id={`${ids}-rooms`}>Câte camere?</SectionLabel>
          <div className="flex flex-wrap gap-2">
            {ROOMS.map((r) => (
              <TogglePill
                key={r.value}
                pressed={draft.rooms.includes(r.value)}
                onClick={() => update({ rooms: toggle(draft.rooms, r.value) })}
              >
                {r.label}
              </TogglePill>
            ))}
          </div>
        </section>

        <section aria-labelledby={`${ids}-budget`}>
          <SectionLabel id={`${ids}-budget`}>Buget maxim</SectionLabel>
          <output
            htmlFor={`${ids}-range`}
            aria-live="off"
            className={cx(
              'block text-[clamp(2rem,1.6rem+1.6vw,2.75rem)] font-medium leading-none tracking-tight',
              noBudget ? 'text-on-surface-variant' : 'text-on-surface'
            )}
          >
            {noBudget ? 'Fără plafon' : formatEur(sliderValue)}
          </output>
          <input
            id={`${ids}-range`}
            type="range"
            min={BUDGET_MIN}
            max={BUDGET_MAX}
            step={BUDGET_STEP}
            value={sliderValue}
            onChange={(e) => update({ budget: Number(e.target.value), budgetTouched: true })}
            aria-labelledby={`${ids}-budget`}
            aria-valuetext={noBudget ? 'Fără plafon' : formatEur(sliderValue)}
            data-unset={noBudget ? '' : undefined}
            className="ob-range mt-4"
            style={{ '--attr-min': BUDGET_MIN, '--attr-max': BUDGET_MAX, '--control-value': sliderValue }}
          />
          <div className="mt-1 flex justify-between text-body-sm text-on-surface-variant" aria-hidden="true">
            <span>{formatEur(BUDGET_MIN)}</span>
            <span>{formatEur(BUDGET_MAX)}</span>
          </div>
          <label className="mt-4 inline-flex cursor-pointer select-none items-center gap-3 text-body-lg text-on-surface">
            <input
              type="checkbox"
              checked={noBudget && draft.budgetTouched}
              onChange={(e) => update({ budget: e.target.checked ? null : DEFAULT_BUDGET, budgetTouched: true })}
              className="h-5 w-5 rounded accent-primary"
            />
            Încă nu am un buget fix
          </label>
        </section>
      </div>
    );
  } else if (stepName === 'musts') {
    body = (
      <div className="flex flex-wrap gap-2.5">
        {mustsFor(draft.oras).map((m) => (
          <TogglePill
            key={m.id}
            icon={MUST_ICONS[m.id]}
            pressed={draft.musts.includes(m.id)}
            onClick={() => update({ musts: toggle(draft.musts, m.id) })}
          >
            {m.label}
          </TogglePill>
        ))}
      </div>
    );
  } else if (stepName === 'finance') {
    body = (
      <div className="space-y-8">
        <fieldset>
          <legend className="mb-3 text-title-md text-on-surface">Cum plătești?</legend>
          <div className="flex flex-wrap gap-2">
            {FINANTARE.map((o) => (
              <RadioPill
                key={o.value}
                name={`${ids}-fin`}
                value={o.value}
                checked={draft.finantare === o.value}
                onChange={() => update({ finantare: o.value })}
              >
                {o.label}
              </RadioPill>
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend className="mb-3 text-title-md text-on-surface">Când vrei să cumperi?</legend>
          <div className="flex flex-wrap gap-2">
            {ORIZONT.map((o) => (
              <RadioPill
                key={o.value}
                name={`${ids}-when`}
                value={o.value}
                checked={draft.orizont === o.value}
                onChange={() => update({ orizont: o.value })}
              >
                {o.label}
              </RadioPill>
            ))}
          </div>
        </fieldset>
      </div>
    );
  } else {
    const tags = summaryTags(draft);
    body = (
      <div className="space-y-6">
        {tags.length > 0 && (
          <ul role="list" aria-label="Profilul tău" className="flex flex-wrap gap-2">
            {tags.map((t, i) => (
              <li
                key={t}
                style={{ '--i': i }}
                className="ob-tag inline-flex min-h-9 items-center rounded-full bg-secondary-container px-4 text-label-lg text-on-secondary-container"
              >
                {t}
              </li>
            ))}
          </ul>
        )}
        {save.state === 'saving' && (
          <p role="status" className="flex items-center gap-2.5 text-body-lg text-on-surface-variant">
            <Spinner className="h-5 w-5" />
            Salvăm profilul…
          </p>
        )}
        {save.state === 'error' && (
          <div role="alert" className="flex flex-wrap items-center gap-3 rounded-2xl bg-error-container px-4 py-3 text-on-error-container">
            <span className="flex-1 text-body-md">{save.error}</span>
            <Button variant="text" icon={RotateCcw} onClick={runSave} className="!text-on-error-container">
              Reîncearcă
            </Button>
          </div>
        )}
        <p className="text-body-md text-on-surface-variant">
          Poți schimba oricând totul din Profil. Agentul învață și din conversații ce îți place.
        </p>
      </div>
    );
  }

  const answered = stepAnswered(stepName, draft);
  const heading = done ? (name ? `Gata, ${name}!` : 'Gata!') : COPY[stepName].title;
  const lead = done
    ? 'Agentul aplică de acum aceste preferințe la fiecare căutare.'
    : COPY[stepName].lead;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby={`${ids}-heading`}
      className="ob-backdrop fixed inset-0 z-[60] flex flex-col pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)] pt-[env(safe-area-inset-top)] text-on-surface"
    >
      <div className="mx-auto flex w-full max-w-3xl items-center gap-3 px-3 pt-3 sm:px-6 sm:pt-5">
        {step > 0 && !done ? (
          <IconButton icon={ArrowLeft} label="Înapoi" onClick={back} />
        ) : (
          <span aria-hidden="true" className="h-10 w-10 shrink-0" />
        )}
        <div className="flex flex-1 gap-1.5" aria-hidden="true">
          {Array.from({ length: QUESTION_COUNT }, (_, i) => (
            <span
              key={i}
              className={cx(
                'h-1.5 flex-1 rounded-full transition-colors duration-300 ease-standard',
                i <= step ? 'bg-primary' : 'bg-on-surface/12'
              )}
            />
          ))}
        </div>
        {done ? (
          <span aria-hidden="true" className="h-10 w-[5.5rem] shrink-0" />
        ) : (
          <Button variant="text" onClick={onSkip} className="shrink-0">
            Mai târziu
          </Button>
        )}
      </div>

      <div className="scroll-thin min-h-0 flex-1 overflow-y-auto [scrollbar-gutter:stable]">
        <div key={stepName} className="ob-step mx-auto w-full max-w-3xl px-4 pb-10 pt-6 sm:px-10 sm:pt-12">
          <p className="flex items-center gap-2 text-label-lg text-primary">
            {done && <Sparkles aria-hidden="true" className="h-4 w-4" />}
            {done ? 'Profilul tău e gata' : `Pasul ${step + 1} din ${QUESTION_COUNT}`}
          </p>
          <h1
            ref={headingRef}
            id={`${ids}-heading`}
            tabIndex={-1}
            className="mt-2 text-[clamp(1.875rem,1.2rem+2.6vw,3rem)] font-medium leading-[1.1] tracking-tight focus:outline-none"
          >
            {done ? <span className="ai-gradient-text">{heading}</span> : heading}
          </h1>
          <p className="mt-3 max-w-xl text-body-lg text-on-surface-variant">{lead}</p>
          <div className="mt-8 sm:mt-10">{body}</div>
        </div>
      </div>

      <div className="border-t border-outline-variant/40 bg-surface/85 px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 backdrop-blur-md sm:px-6">
        <div className="mx-auto flex w-full max-w-3xl flex-col-reverse gap-2 sm:flex-row sm:items-center sm:justify-end sm:gap-3 sm:px-4">
          {done ? (
            <>
              <Button
                variant="text"
                className="h-12"
                disabled={save.state === 'saving'}
                onClick={() => onFinish({ search: false })}
              >
                Intră în Studio
              </Button>
              <Button
                icon={Search}
                className="h-12 px-7 text-title-sm"
                disabled={save.state !== 'saved'}
                onClick={() => onFinish({ search: true, prompt: firstSearchPrompt(draft) })}
              >
                Arată-mi primele potriviri
              </Button>
            </>
          ) : (
            <Button
              variant={answered ? 'filled' : 'tonal'}
              trailingIcon={ArrowRight}
              className="h-12 px-8 text-title-sm"
              onClick={next}
            >
              {answered ? 'Continuă' : 'Sari peste'}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
