import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { DossierPanel } from './DossierPanel.jsx';

vi.mock('../lib/api.js', () => ({
  fetchDossier: vi.fn(async () => ({
    kind: 'campaign', id: 'MMB26-LIDL-COOK', title: 'Lidl Let Us Cook', as_of: '2026-12-12',
    chapters: [
      { id: 'rezumat', title: 'Rezumat', markdown: '**Brand:** [Lidl](#node=brand:lidl)' },
      { id: 'eficienta', title: 'Eficiență', markdown: 'Dovezi insuficiente.' },
    ],
  })),
  dossierMarkdownUrl: (kind, id) => `/api/dossier/${kind}/${id}?format=md`,
}));

describe('DossierPanel', () => {
  it('asks for a dossier when none is open', () => {
    render(<DossierPanel dossier={null} />);
    expect(screen.getByText(/Deschide dosarul Lidl/)).toBeInTheDocument();
  });

  it('shows the chapters and sends entity links to the graph', async () => {
    const onFocusNode = vi.fn();
    render(<DossierPanel dossier={{ kind: 'campaign', id: 'MMB26-LIDL-COOK' }} onFocusNode={onFocusNode} />);
    expect(await screen.findByRole('heading', { name: 'Lidl Let Us Cook' })).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Cuprins' })).toHaveTextContent('Eficiență');
    expect(screen.getByRole('link', { name: /Descarcă Markdown/ })).toHaveAttribute('href', '/api/dossier/campaign/MMB26-LIDL-COOK?format=md');
    await userEvent.click(await screen.findByRole('link', { name: 'Lidl' }));
    expect(onFocusNode).toHaveBeenCalledWith('brand:lidl');
  });
});
