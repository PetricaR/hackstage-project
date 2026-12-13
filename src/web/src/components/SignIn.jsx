import React from 'react';
import { Network, ShieldCheck, Target } from 'lucide-react';
import { SIGN_IN_URL } from '../lib/api.js';
import { AiMark } from './ui.jsx';

// What `/oauth/callback` reports back in `?conectare=` when a sign-in did not complete.
const OUTCOMES = {
  expirat: 'Conectarea a expirat sau a început în alt browser. Încearcă din nou.',
  anulat: 'Ai anulat conectarea cu Google.',
  eroare: 'Google nu a putut confirma contul. Încearcă din nou.',
  email: 'Contul Google nu are o adresă de email confirmată.',
  suspendat: 'Acest cont a fost suspendat.',
};

const FEATURES = [
  { icon: Network, title: 'Piața de talente, într-un graf', desc: 'Talente, branduri, campanii, agenții și festivaluri, fiecare cu sursa lui.' },
  { icon: Target, title: 'Talente alese cu scor explicat', desc: 'Potrivirea, influența, recența și audiența, calculate în cod, nu ghicite.' },
  { icon: ShieldCheck, title: 'Exclusivitățile, verificate', desc: 'Cine a lucrat recent cu un competitor iese din listă, cu motivul spus.' },
];

function GoogleMark() {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className="h-5 w-5">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </svg>
  );
}

/**
 * The public Studio's front door: anyone may open the page, and the agent
 * starts after "Continuă cu Google". Only the basic profile is asked for;
 * the first sign-in then opens the guided setup.
 */
export function SignIn({ outcome }) {
  const message = OUTCOMES[outcome];
  return (
    <div className="ob-backdrop flex min-h-dvh w-full flex-col overflow-y-auto pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)] pt-[env(safe-area-inset-top)] text-on-surface">
      <header className="mx-auto flex w-full max-w-5xl items-center gap-2 px-4 pt-5 sm:px-8 sm:pt-8">
        <AiMark className="h-6 w-6" />
        <span className="text-title-lg font-medium tracking-tight">WBT Influence Room</span>
      </header>

      <main className="mx-auto grid w-full max-w-5xl flex-1 items-center gap-10 px-4 py-10 sm:px-8 lg:grid-cols-[1.25fr_1fr] lg:gap-14">
        <section className="ob-step">
          <h1 className="text-[clamp(2.25rem,1.2rem+2.6vw,3.25rem)] font-medium leading-[1.06] tracking-tight">
            De la brief la campanie.
            <span className="ai-gradient-text block">Cu fiecare cifră verificabilă.</span>
          </h1>
          <p className="mt-5 max-w-xl text-body-lg text-on-surface-variant">
            Strategul AI al WBT pentru influencer marketing: audit, hartă de influență, talente, strategie și plan de
            campanie, pe datele pieței de talente din România.
          </p>

          {message && (
            <p role="alert" className="mt-6 max-w-xl rounded-2xl bg-error-container px-4 py-3 text-body-md text-on-error-container">
              {message}
            </p>
          )}

          <div className="mt-8 flex flex-col items-start gap-3">
            <a
              href={SIGN_IN_URL}
              className="inline-flex h-14 items-center gap-3 rounded-full bg-on-surface pl-5 pr-7 text-title-md font-medium text-surface shadow-elevation-2 transition-[transform,box-shadow] duration-200 ease-standard hover:shadow-elevation-3 active:scale-[0.98]"
            >
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-white">
                <GoogleMark />
              </span>
              Continuă cu Google
            </a>
            <p className="max-w-md text-body-sm text-on-surface-variant">
              Folosim doar numele, emailul și poza contului Google; nu cerem acces la Gmail sau Drive.
            </p>
          </div>
        </section>

        <ul role="list" className="grid gap-3">
          {FEATURES.map(({ icon: Icon, title, desc }, i) => (
            <li
              key={title}
              style={{ '--i': i }}
              className="ob-tag flex items-start gap-4 rounded-3xl bg-surface-container/80 p-5 backdrop-blur-sm"
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-primary-container text-on-primary-container">
                <Icon aria-hidden="true" className="h-5 w-5" />
              </span>
              <span>
                <span className="block text-title-md text-on-surface">{title}</span>
                <span className="mt-0.5 block text-body-md text-on-surface-variant">{desc}</span>
              </span>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
