import React, { useState } from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { Composer } from './Composer.jsx';
import { PropertyCard } from './PropertyCard.jsx';
import { SwipeDrawer } from './SwipeDrawer.jsx';
import { TopBar } from './TopBar.jsx';
import { OverflowMenu } from './ui.jsx';

function ComposerHarness({ onSend }) {
  const [value, setValue] = useState('');
  return (
    <Composer
      value={value}
      onChange={setValue}
      attachments={[]}
      onAddFiles={() => {}}
      onRemoveAttachment={() => {}}
      onSend={onSend}
      onStop={() => {}}
      isStreaming={false}
    />
  );
}

describe('Composer', () => {
  it('is a form whose Send button stays focusable but inert while empty', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ComposerHarness onSend={onSend} />);

    expect(screen.getByRole('form', { name: 'Compune mesajul' })).toBeInTheDocument();
    const send = screen.getByRole('button', { name: 'Trimite' });
    expect(send).toHaveAttribute('type', 'submit');
    expect(send).toHaveAttribute('aria-disabled', 'true');
    expect(send).not.toBeDisabled();

    await user.click(send);
    expect(onSend).not.toHaveBeenCalled();

    await user.type(screen.getByRole('textbox', { name: 'Mesaj către agent' }), 'Salut{Enter}');
    expect(onSend).toHaveBeenCalledTimes(1);
  });

  it('keeps Shift+Enter as a newline', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ComposerHarness onSend={onSend} />);
    const box = screen.getByRole('textbox', { name: 'Mesaj către agent' });
    await user.type(box, 'unu{Shift>}{Enter}{/Shift}doi');
    expect(box).toHaveValue('unu\ndoi');
    expect(onSend).not.toHaveBeenCalled();
  });
});

describe('OverflowMenu', () => {
  it('implements the menu-button keyboard contract', async () => {
    const onRename = vi.fn();
    const user = userEvent.setup();
    render(
      <OverflowMenu
        label="Opțiuni"
        items={[
          { label: 'Redenumește', onSelect: onRename },
          { label: 'Șterge', onSelect: () => {} },
        ]}
      />
    );
    const trigger = screen.getByRole('button', { name: 'Opțiuni' });
    expect(trigger).toHaveAttribute('aria-haspopup', 'menu');
    await user.click(trigger);
    // The popover path toggles via the native `toggle` event; jsdom may not
    // implement it, so open explicitly when needed.
    const menu = document.getElementById(trigger.getAttribute('aria-controls'));
    if (menu.showPopover && !trigger.getAttribute('aria-expanded').includes('true')) {
      menu.showPopover?.();
      menu.dispatchEvent(Object.assign(new Event('toggle'), { newState: 'open' }));
    }
    await waitFor(() => expect(screen.getAllByRole('menuitem', { hidden: true })[0]).toHaveFocus());
    fireEvent.keyDown(menu, { key: 'End' });
    expect(screen.getAllByRole('menuitem', { hidden: true })[1]).toHaveFocus();
    fireEvent.keyDown(menu, { key: 'ArrowDown' });
    expect(screen.getAllByRole('menuitem', { hidden: true })[0]).toHaveFocus();
    await user.click(screen.getAllByRole('menuitem', { hidden: true })[0]);
    expect(onRename).toHaveBeenCalledTimes(1);
  });
});

describe('SwipeDrawer', () => {
  it('moves focus in on open and closes on Escape', async () => {
    function Harness() {
      const [open, setOpen] = useState(false);
      return (
        <>
          <button type="button" onClick={() => setOpen(true)}>
            Deschide
          </button>
          <SwipeDrawer open={open} onClose={() => setOpen(false)} label="Navigare" width="20rem">
            <button type="button">În sertar</button>
          </SwipeDrawer>
          <span data-testid="state">{open ? 'open' : 'closed'}</span>
        </>
      );
    }
    const user = userEvent.setup();
    render(<Harness />);
    await user.click(screen.getByRole('button', { name: 'Deschide' }));
    expect(screen.getByRole('dialog', { name: 'Navigare', hidden: true })).toHaveAttribute('aria-modal', 'true');
    await waitFor(() => expect(screen.getByRole('button', { name: 'În sertar', hidden: true })).toHaveFocus());
    await user.keyboard('{Escape}');
    expect(screen.getByTestId('state')).toHaveTextContent('closed');
  });
});

describe('Tooltips', () => {
  it('uses data-tooltip instead of title attributes', () => {
    const { container } = render(<OverflowMenu label="Opțiuni" items={[{ label: 'A', onSelect: () => {} }]} />);
    expect(container.querySelector('[title]')).toBeNull();
    expect(screen.getByRole('button', { name: 'Opțiuni' })).toHaveAttribute('data-tooltip', 'Opțiuni');
  });
});

describe('TopBar user badge', () => {
  it('prefers real profile name initials over email prefix and opens OAuth on click', async () => {
    const onConnectDrive = vi.fn();
    const user = userEvent.setup();
    render(
      <TopBar
        sessionTitle=""
        agentInfo={{
          user: { email: 'petrica.radan@formare.dev', name: 'Radan Petrica', picture: '' },
          oauth: { connected: true, account_email: 'petrica.radan@formare.dev', account_name: 'Radan Petrica' },
        }}
        showNavButton={false}
        navOpen={false}
        onOpenNav={() => {}}
        workspaceOpen={false}
        onToggleWorkspace={() => {}}
        workspaceBadge={0}
        onConnectDrive={onConnectDrive}
      />
    );
    const badge = screen.getByRole('button', { name: /Cont: Radan Petrica/i });
    expect(badge).toHaveTextContent('RP');
    await user.click(badge);
    expect(onConnectDrive).toHaveBeenCalledTimes(1);
  });

  it('renders only a single Google Auth button in TopBar when disconnected', async () => {
    const onConnectDrive = vi.fn();
    const user = userEvent.setup();
    render(
      <TopBar
        sessionTitle=""
        agentInfo={{
          user: { email: 'petrica.radan@formare.dev', name: 'Radan Petrica', picture: '' },
          oauth: { connected: false },
        }}
        showNavButton={false}
        navOpen={false}
        onOpenNav={() => {}}
        workspaceOpen={false}
        onToggleWorkspace={() => {}}
        workspaceBadge={0}
        onConnectDrive={onConnectDrive}
      />
    );
    const authButtons = screen.getAllByRole('button', { name: /Cont: Radan Petrica/i });
    expect(authButtons).toHaveLength(1);
    expect(authButtons[0]).toHaveTextContent('Conectează Google');
    await user.click(authButtons[0]);
    expect(onConnectDrive).toHaveBeenCalledTimes(1);
  });

  it('renders Google profile picture when available', () => {
    const { container } = render(
      <TopBar
        sessionTitle=""
        agentInfo={{
          user: {
            email: 'petrica.radan@formare.dev',
            name: 'Radan Petrica',
            picture: 'https://lh3.googleusercontent.com/a/test-avatar',
          },
          oauth: {
            connected: true,
            account_email: 'petrica.radan@formare.dev',
            account_name: 'Radan Petrica',
            account_picture: 'https://lh3.googleusercontent.com/a/test-avatar',
          },
        }}
        showNavButton={false}
        navOpen={false}
        onOpenNav={() => {}}
        workspaceOpen={false}
        onToggleWorkspace={() => {}}
        workspaceBadge={0}
        onConnectDrive={() => {}}
      />
    );
    const img = container.querySelector('img');
    expect(img).not.toBeNull();
    expect(img).toHaveAttribute('src', 'https://lh3.googleusercontent.com/a/test-avatar');
  });
});

import { UserProfileModal } from './UserProfileModal.jsx';

describe('TopBar & UserProfileModal', () => {
  it('calls onOpenProfile and displays activeFilterCount badge when provided', async () => {
    const onOpenProfile = vi.fn();
    const user = userEvent.setup();
    render(
      <TopBar
        sessionTitle=""
        agentInfo={{
          user: { email: 'petrica.radan@formare.dev', name: 'Radan Petrica', picture: '' },
          oauth: { connected: true, account_email: 'petrica.radan@formare.dev', account_name: 'Radan Petrica' },
        }}
        showNavButton={false}
        navOpen={false}
        onOpenNav={() => {}}
        workspaceOpen={false}
        onToggleWorkspace={() => {}}
        workspaceBadge={0}
        onConnectDrive={() => {}}
        onOpenProfile={onOpenProfile}
        activeFilterCount={5}
      />
    );
    const badge = screen.getByRole('button', { name: /Cont: Radan Petrica/i });
    expect(badge).toHaveTextContent('Profil (5)');
    await user.click(badge);
    expect(onOpenProfile).toHaveBeenCalledTimes(1);
  });

  it('lets the user configure Imobiliare.ro filters with 1-click presets and manage Memory Bank', async () => {
    const onSaveProfile = vi.fn().mockResolvedValue({});
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init = {}) => {
      const method = init.method || 'GET';
      const body =
        method === 'GET'
          ? {
              enabled: true,
              memories: [
                {
                  id: '2468619658391977984',
                  fact: 'Utilizatorul preferă vedere spre parc și lumină naturală.',
                  topics: ['criterii_cautare'],
                  updated_at: '2026-10-18T10:00:00+00:00',
                },
              ],
            }
          : { status: 'ok' };
      return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
    });
    const user = userEvent.setup();
    render(
      <UserProfileModal
        open={true}
        onClose={() => {}}
        userId="petrica.radan@formare.dev"
        agentInfo={{
          user: { email: 'petrica.radan@formare.dev', name: 'Radan Petrica' },
          oauth: { connected: true, account_email: 'petrica.radan@formare.dev' },
        }}
        profile={{
          enabled: true,
          auto_learn: true,
          tip_tranzactie: 'vanzare',
          tip_proprietate: 'apartament',
          oras: 'București',
          zone_preferate: ['Tineretului'],
          camere: [2],
          pret_max_eur: 140000,
          compartimentare: 'decomandat',
          exclude_parter: true,
        }}
        onSaveProfile={onSaveProfile}
        onResetProfile={() => {}}
        onSaveAndSearch={() => {}}
        onConnectDrive={() => {}}
      />
    );

    // Apply 1-click preset for 3 rooms family
    await user.click(screen.getByRole('button', { name: /3 cam · ≤ 190k € · Parcare & 2 băi/i }));

    // Switch to Memory Bank tab: memories come from Vertex AI Memory Bank, not the profile
    await user.click(screen.getByRole('tab', { name: /Memory Bank AI/i }));
    expect(await screen.findByText('Utilizatorul preferă vedere spre parc și lumină naturală.')).toBeInTheDocument();
    expect(screen.getByText('Criterii de căutare')).toBeInTheDocument();
    expect(fetchMock.mock.calls[0][0]).toContain('/api/agent/memories?user_id=petrica.radan%40formare.dev');

    // Deleting one goes to the API and drops it from the list
    await user.click(screen.getByRole('button', { name: 'Șterge memoria' }));
    await waitFor(() =>
      expect(screen.queryByText('Utilizatorul preferă vedere spre parc și lumină naturală.')).not.toBeInTheDocument()
    );
    const [deleteUrl, deleteInit] = fetchMock.mock.calls.at(-1);
    expect(deleteUrl).toContain('/api/agent/memories/2468619658391977984');
    expect(deleteInit.method).toBe('DELETE');

    // Save profile
    await user.click(screen.getByRole('button', { name: 'Salvează profilul' }));
    expect(onSaveProfile).toHaveBeenCalledTimes(1);
    expect(onSaveProfile.mock.calls[0][0]).toMatchObject({
      camere: [3],
      suprafata_min_mp: 70,
      compartimentare: 'decomandat',
      exclude_parter: true,
    });
    expect(onSaveProfile.mock.calls[0][0]).not.toHaveProperty('memory_bank');
    fetchMock.mockRestore();
  });
});

describe('PropertyCard', () => {
  const ITEM = {
    id: '275955779',
    title: 'Apartament 3 Camere Tineretului',
    url: 'https://www.imobiliare.ro/oferta/apartament-275955779',
    price_eur: 173500,
    usable_sqm: 70,
    rooms: 3,
    layout: 'decomandat',
    floor: 8,
    floors_total: 9,
    year_built: 1985,
    location: 'Tineretului, Sector 4',
    metro_distance_m: 518,
    thumbnail: 'https://i.roamcdn.net/prop/imo/cover.jpg',
    photo_count: 10,
    seller_type: 'individual',
    days_on_market: 180,
    commission_zero: true,
  };

  it('shows the cover photo and the facts a buyer scans for', () => {
    const { container } = render(<PropertyCard item={ITEM} onAppraise={() => {}} />);
    expect(container.querySelector('img')).toHaveAttribute('src', ITEM.thumbnail);
    expect(screen.getByText('10')).toBeInTheDocument();
    for (const text of ['173.500 €', '3 cam.', 'Decomandat', 'Et. 8/9', '1985', 'Proprietar', 'Comision 0%', '180 de zile']) {
      expect(screen.getByText(text)).toBeInTheDocument();
    }
    expect(screen.getByRole('link', { name: ITEM.title })).toHaveAttribute('href', ITEM.url);
    expect(container.querySelector('[title]')).toBeNull();
  });

  it('falls back to a placeholder when the photo fails to load', () => {
    const { container } = render(<PropertyCard item={ITEM} />);
    fireEvent.error(container.querySelector('img'));
    expect(container.querySelector('img')).toBeNull();
    expect(screen.getByText('Imobiliare.ro')).toBeInTheDocument();
  });

  it('passes the listing id to Evaluează', async () => {
    const onAppraise = vi.fn();
    render(<PropertyCard item={ITEM} onAppraise={onAppraise} />);
    await userEvent.setup().click(screen.getByRole('button', { name: /Evaluează/ }));
    expect(onAppraise).toHaveBeenCalledWith('275955779');
  });
});
