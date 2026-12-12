import { describe, expect, it } from 'vitest';
import { buildOnboardingPatch, firstSearchPrompt, initialDraft, mustsFor, stepAnswered, summaryTags } from './onboarding.js';

const NOW = new Date('2026-10-19T10:00:00Z');
const STAMP = { enabled: true, onboarding_completed_at: '2026-10-19T10:00:00.000Z' };

describe('guided setup answers', () => {
  it('starts from the saved profile and, untouched, changes nothing but the stamp', () => {
    const profile = {
      oras: 'București',
      zone_preferate: ['Titan'],
      camere: [2],
      pret_max_eur: 700000, // above the slider's range: kept, since the slider was not moved
      fara_risc_seismic: true,
      an_constructie_min: 1985,
      dotari: ['lift'],
    };
    const draft = initialDraft(profile);
    expect(draft.musts).toEqual(['seismic']);
    expect(buildOnboardingPatch(draft, profile, NOW)).toEqual(STAMP);
  });

  it('switches deal-breakers on and off and leaves the other filters alone', () => {
    const profile = { oras: 'București', fara_risc_seismic: true, an_constructie_min: 1985, dotari: ['lift'] };
    const draft = { ...initialDraft(profile), musts: ['nou', 'parcare', 'centrala', 'metrou'] };
    expect(buildOnboardingPatch(draft, profile, NOW)).toEqual({
      ...STAMP,
      fara_risc_seismic: false,
      an_constructie_min: 2000,
      dotari: ['lift', 'parcare'],
      incalzire: ['centrala_proprie'],
      distanta_metrou_max_m: 800,
    });
  });

  it('offers the metro only where there is one', () => {
    expect(mustsFor('București').some((m) => m.id === 'metrou')).toBe(true);
    expect(mustsFor('Cluj-Napoca').some((m) => m.id === 'metrou')).toBe(false);
    const draft = { ...initialDraft({}), oras: 'Cluj-Napoca', musts: ['seismic', 'metrou'] };
    expect(buildOnboardingPatch(draft, {}, NOW)).toEqual({ ...STAMP, oras: 'Cluj-Napoca' });
  });

  it('writes the budget only once the client set it', () => {
    const profile = { pret_max_eur: 180000 };
    const draft = initialDraft(profile);
    expect(buildOnboardingPatch(draft, profile, NOW)).not.toHaveProperty('pret_max_eur');
    expect(buildOnboardingPatch({ ...draft, budget: 120000, budgetTouched: true }, profile, NOW).pret_max_eur).toBe(120000);
    expect(buildOnboardingPatch({ ...draft, budget: null, budgetTouched: true }, profile, NOW).pret_max_eur).toBeNull();
  });

  it('says which steps were answered and sums the answers up', () => {
    const draft = {
      ...initialDraft({}),
      persona: 'investitie',
      zones: ['Tineretului', 'Timpuri Noi', 'Văcărești', 'Unirii'],
      rooms: [3, 1],
      budget: 120000,
      musts: ['seismic'],
      finantare: 'credit',
    };
    expect(stepAnswered('finance', initialDraft({}))).toBe(false);
    expect(stepAnswered('finance', draft)).toBe(true);
    expect(summaryTags(draft)).toEqual([
      'Investiție',
      'București',
      'Tineretului, Timpuri Noi, Văcărești +1',
      'Garsonieră–3 camere',
      'până la 120.000 €',
      'Fără risc seismic',
      'Credit ipotecar',
    ]);
    expect(firstSearchPrompt(draft)).toMatch(/randamentul brut din chirie/);
    expect(firstSearchPrompt({ ...draft, persona: 'prima_locuinta' })).not.toMatch(/chirie/);
  });
});
