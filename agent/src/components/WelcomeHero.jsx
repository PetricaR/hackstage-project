import React from 'react';
import { BookOpen, ChartColumn, Compass, FileText, Gauge, Map, ShieldCheck, Swords, UserPlus, Users } from 'lucide-react';
import { firstName } from '../lib/format.js';

// The Influence Room workflow, one entry point per module. Prompts use brands that are in the graph.
const WORKFLOW_CARDS = [
  {
    icon: FileText,
    tone: 'bg-[#D3E3FD] text-[#0842A0] dark:bg-[#0842A0] dark:text-[#D3E3FD]',
    title: 'Pornește de la un brief',
    desc: 'Brief → audit → hartă de influență → talente → strategie → campanie.',
    badge: 'Workflow complet',
    prompt:
      'Coca-Cola vrea o campanie de vară cu muzică pentru tineri 18–30 de ani, urban, în România. Fără concurență directă la talente. Buget 120.000 EUR, perioada iunie–august 2027. Obiectiv: awareness și participare la festivaluri. Canale: Instagram, TikTok, festivaluri.',
  },
  {
    icon: Compass,
    tone: 'bg-[#C4EED0] text-[#0F5223] dark:bg-[#0F5223] dark:text-[#C4EED0]',
    title: 'Auditează comunicarea unui brand',
    desc: 'Campanii, talente, agenții, festivaluri și ce fac competitorii.',
    badge: 'Audit',
    prompt: 'Fă un audit de comunicare pentru IQOS: ce campanii, talente, agenții și festivaluri are în graf și ce fac competitorii lui.',
  },
  {
    icon: Map,
    tone: 'bg-[#FFDF99] text-[#5C3F00] dark:bg-[#5C3F00] dark:text-[#FFDF99]',
    title: 'Harta de influență',
    desc: 'Creatori, branduri cu public comun, evenimente și agenții din jurul brandului.',
    badge: 'Hartă',
    prompt: 'Construiește harta de influență pentru Wizz Air: creatori, branduri partenere cu public comun, festivaluri și agenții.',
  },
  {
    icon: Users,
    tone: 'bg-[#EADDFF] text-[#4F378B] dark:bg-[#4F378B] dark:text-[#EADDFF]',
    title: 'Găsește talente pentru o categorie',
    desc: 'Talente WBT cu istoric în categorie, scor explicat.',
    badge: 'Talente',
    prompt: 'Ce talente din rosterul WBT au istoric în beauty / cosmetics? Propune 6 și explică scorul fiecăruia.',
  },
  {
    icon: ShieldCheck,
    tone: 'bg-[#C2E7FF] text-[#004A77] dark:bg-[#004A77] dark:text-[#C2E7FF]',
    title: 'Verifică exclusivități',
    desc: 'Cine a lucrat recent cu un competitor din aceeași subcategorie.',
    badge: 'Exclusivitate',
    prompt: 'Pot lucra Alina Ceușan, Antonia și Irina Rimes cu Maybelline fără conflict de exclusivitate?',
  },
  {
    icon: ChartColumn,
    tone: 'bg-[#FFD8E4] text-[#8C1D3F] dark:bg-[#8C1D3F] dark:text-[#FFD8E4]',
    title: 'Raport de campanie',
    desc: 'KPI, conținut și cronologie pentru o campanie cercetată.',
    badge: 'Raport',
    prompt: 'Fă raportul campaniei Coca-Cola on Tour (MMB26-COKE-TOUR): KPI-uri, conținut, talente, cronologie și ce lipsește din date.',
  },
  {
    icon: Gauge,
    tone: 'bg-[#C4EED0] text-[#0F5223] dark:bg-[#0F5223] dark:text-[#C4EED0]',
    title: 'Cât de eficientă a fost campania',
    desc: 'Țintă vs realizat, conținut vs normalul creatorului, premii, ce lipsește.',
    badge: 'Eficiență',
    prompt: 'Cât de eficientă a fost campania Lidl Let Us Cook (MMB26-LIDL-COOK)? Fă și raportul pentru client ca PDF și prezentare.',
  },
  {
    icon: Swords,
    tone: 'bg-[#FFDF99] text-[#5C3F00] dark:bg-[#5C3F00] dark:text-[#FFDF99]',
    title: 'Concurența cu alte agenții',
    desc: 'Roster, clienți, campanii, premii și talente comune cu WBT.',
    badge: 'Concurență',
    prompt: 'Compară WBT cu Squad Influencers și Influence Room (influenceroom.ro): roster, clienți, premii și talentele comune.',
  },
  {
    icon: UserPlus,
    tone: 'bg-[#EADDFF] text-[#4F378B] dark:bg-[#4F378B] dark:text-[#EADDFF]',
    title: 'Talente noi, în afara rosterului',
    desc: 'Creatori din graf care nu sunt la WBT, cu statut și scor explicat.',
    badge: 'Discovery',
    prompt: 'Găsește talente noi pentru Lidl, în afara rosterului WBT, și verifică-le calitatea audienței.',
  },
  {
    icon: BookOpen,
    tone: 'bg-[#D3E3FD] text-[#0842A0] dark:bg-[#0842A0] dark:text-[#D3E3FD]',
    title: 'Dosarul unui brand',
    desc: 'Campanii, agenții, talente, competitori și feedback, într-un singur loc.',
    badge: 'Dosar',
    prompt: 'Deschide dosarul brandului Lidl.',
  },
];

export function WelcomeHero({ userName, onSelectPrompt, disabled, workspace = true }) {
  const name = firstName(userName);
  const cards = workspace ? WORKFLOW_CARDS : WORKFLOW_CARDS.filter((c) => !c.workspace);
  return (
    <div className="flex w-full flex-col px-4 pb-4 pt-4">
      <h2 className="animate-rise-in text-[1.5rem] font-normal leading-8 tracking-tight">
        <span className="ai-gradient-text font-medium">{name ? `Bună, ${name}` : 'Bună'}</span>
        <span className="block text-on-surface-variant/75">Cu ce te ajut azi?</span>
      </h2>

      <h3 className="sr-only">Sugestii</h3>
      <div className="mt-4 flex flex-col gap-2">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <button
              key={card.title}
              type="button"
              disabled={disabled}
              onClick={() => onSelectPrompt(card.prompt)}
              className="group flex items-start gap-3 rounded-2xl border border-outline-variant/60 bg-surface-container-low p-2.5 text-left transition-all duration-200 ease-standard hover:border-outline-variant hover:bg-surface-container hover:shadow-elevation-1 disabled:pointer-events-none disabled:opacity-60"
            >
              <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${card.tone}`}>
                <Icon aria-hidden="true" className="h-5 w-5" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                  <span className="text-title-sm font-medium text-on-surface transition-colors group-hover:text-primary">{card.title}</span>
                  <span className="rounded-full bg-surface-container-high px-2 py-0.5 text-label-sm text-on-surface-variant">{card.badge}</span>
                </span>
                <span className="mt-0.5 block text-body-sm text-on-surface-variant">{card.desc}</span>
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
