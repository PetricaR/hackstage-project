import React from 'react';
import { ArrowUpRight, Building2, Calculator, Compass, FilePlus2, FolderSearch, Layers } from 'lucide-react';
import { firstName } from '../lib/format.js';

const WORKFLOW_CARDS = [
  {
    icon: Building2,
    tone: 'bg-[#D3E3FD] text-[#0842A0] dark:bg-[#0842A0] dark:text-[#D3E3FD]',
    badge: 'Imobiliare.ro',
    title: 'Caută apartamente cu linkuri directe',
    desc: 'Filtrează după zonă, buget, camere, etaj și distanța până la metrou.',
    prompt:
      'Caută pe Imobiliare.ro apartamente de vânzare cu 3 camere în zona Tineretului sau Timpuri Noi, București, buget maxim 220.000 EUR, etaj intermediar. Include pentru fiecare anunț prețul, suprafața utilă, anul construcției și linkul complet către imobiliare.ro.',
  },
  {
    icon: Calculator,
    tone: 'bg-[#C4EED0] text-[#0F5223] dark:bg-[#0F5223] dark:text-[#C4EED0]',
    badge: 'Evaluare + PDF',
    title: 'Evaluează un apartament',
    desc: 'Preț corect de piață din comparabile și raport PDF complet.',
    prompt:
      'Evaluează un apartament cu 3 camere, 74 mp utili, etaj 4 din 8, construit în 1986 în zona Tineretului, București, listat la 195.000 EUR, și generează un raport PDF complet de evaluare.',
  },
  {
    icon: FolderSearch,
    tone: 'bg-[#FFDF99] text-[#5C3F00] dark:bg-[#5C3F00] dark:text-[#FFDF99]',
    badge: 'Google Drive',
    workspace: true,
    title: 'Analizează dosarul din Drive',
    desc: 'Citește schițe cadastrale, relevee, fotografii și documente.',
    prompt:
      'Caută în Google Drive dosarele sau documentele mele imobiliare recente și fă un rezumat al fișierelor găsite.',
  },
  {
    icon: FilePlus2,
    tone: 'bg-[#EADDFF] text-[#4F378B] dark:bg-[#4F378B] dark:text-[#EADDFF]',
    badge: 'Document .docx',
    workspace: true,
    title: 'Redactează o ofertă de achiziție',
    desc: 'Ofertă fermă argumentată cu comparabile, salvată în Drive.',
    prompt:
      'Redactează o ofertă formală de achiziție (.docx) pentru un apartament de 3 camere în Tineretului (preț listare 195.000 EUR, preț ofertat 178.500 EUR), cu argumente bazate pe comparabilele din piață și salvează documentul.',
  },
  {
    icon: Layers,
    tone: 'bg-[#C2E7FF] text-[#004A77] dark:bg-[#004A77] dark:text-[#C2E7FF]',
    badge: 'Multi-portal',
    title: 'Compară pe IMO360 și ImoRadar24',
    desc: 'Duplicate pe OLX/Storia/Publi24, scăderi de preț, zile în piață.',
    prompt:
      'Caută în IMO360 și ImoRadar24 apartamente cu 3 camere în Sector 4 (Tineretului) sub 200.000 EUR și arată-mi oportunitățile cu cel mai bun scor și istoric de preț.',
  },
  {
    icon: Compass,
    tone: 'bg-[#FFD8E4] text-[#8C1D3F] dark:bg-[#8C1D3F] dark:text-[#FFD8E4]',
    badge: 'Hărți',
    title: 'Auditează vecinătatea',
    desc: 'Metrou, parcuri, școli și magazine pentru orice adresă.',
    prompt:
      'Analizează vecinătățile, distanța până la metrou, parcuri, școli și supermarketuri pentru Bulevardul Tineretului nr. 9, Sector 4, București.',
  },
];

const SOURCES = ['Imobiliare.ro', 'IMO360', 'ImoRadar24', 'Google Maps', 'Google Drive', 'Cloud Storage'];
// What the public Studio, which connects no Workspace account, offers.
const PUBLIC_SOURCES = ['Imobiliare.ro', 'Storia', 'OLX', 'Publi24', 'IMO360', 'Google Maps'];

export function WelcomeHero({ userName, onSelectPrompt, disabled, workspace = true }) {
  const name = firstName(userName);
  const cards = workspace ? WORKFLOW_CARDS : WORKFLOW_CARDS.filter((c) => !c.workspace);
  const sources = workspace ? SOURCES : PUBLIC_SOURCES;
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col px-4 pb-6 pt-[min(7vh,3.5rem)] sm:px-6">
      <h2 className="animate-rise-in text-[clamp(1.85rem,1.3rem+2vw,2.5rem)] font-normal leading-tight tracking-tight">
        <span className="ai-gradient-text font-medium">{name ? `Bună, ${name}` : 'Bună'}</span>
        <span className="mt-0.5 block text-on-surface-variant/75">Cu ce te ajut azi?</span>
      </h2>

      <p className="mt-3.5 max-w-2xl text-body-lg text-on-surface-variant">
        Agentul caută, compară și evaluează proprietăți folosind surse live și îți pregătește documentele.
      </p>
      <ul role="list" className="mt-3.5 flex flex-wrap gap-2" aria-label="Surse conectate">
        {sources.map((s) => (
          <li
            key={s}
            className="inline-flex h-7 items-center gap-1.5 rounded-full border border-outline-variant/70 bg-surface-container-low px-3 text-label-md text-on-surface-variant"
          >
            <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-success/80" />
            {s}
          </li>
        ))}
      </ul>

      <h3 className="sr-only">Sugestii</h3>
      <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <button
              key={card.title}
              type="button"
              disabled={disabled}
              onClick={() => onSelectPrompt(card.prompt)}
              className="group relative flex flex-col justify-between gap-3 rounded-2xl border border-outline-variant/60 bg-surface-container-low p-4 text-left transition-all duration-200 ease-standard hover:-translate-y-0.5 hover:border-outline-variant hover:bg-surface-container hover:shadow-elevation-1 disabled:pointer-events-none disabled:opacity-60"
            >
              <span className="flex w-full items-center justify-between gap-2">
                <span
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl transition-transform duration-200 ease-standard group-hover:scale-105 ${card.tone}`}
                >
                  <Icon aria-hidden="true" className="h-5 w-5" />
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-surface-container-high px-2.5 py-0.5 text-label-sm text-on-surface-variant">
                  {card.badge}
                  <ArrowUpRight
                    aria-hidden="true"
                    className="h-3 w-3 opacity-60 transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:opacity-100"
                  />
                </span>
              </span>
              <span className="min-w-0">
                <span className="block text-title-sm font-medium text-on-surface transition-colors group-hover:text-primary">
                  {card.title}
                </span>
                <span className="mt-1 block text-body-sm leading-relaxed text-on-surface-variant">{card.desc}</span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
