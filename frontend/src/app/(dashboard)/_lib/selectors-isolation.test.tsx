import { act, screen, waitFor } from '@testing-library/react';
import { useEffect } from 'react';
import { describe, expect, it } from 'vitest';
import {
  makeCharacter,
  makeLiveEvent,
  makeLiveTrigger,
  makePayment,
  makeWallet,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { queryKeys } from './api/queries';
import {
  useCharacters,
  useLiveEvents,
  useLiveTriggers,
  useWallet,
} from './selectors';

const counts = {
  characters: 0,
  wallet: 0,
  triggers: 0,
  events: 0,
};

function CharactersProbe() {
  const characters = useCharacters();
  useEffect(() => {
    counts.characters += 1;
  });
  return <span>characters {characters[0]?.name ?? 'none'}</span>;
}

function WalletProbe() {
  const wallet = useWallet();
  useEffect(() => {
    counts.wallet += 1;
  });
  return <span>wallet {wallet.balance}</span>;
}

function TriggersProbe() {
  const triggers = useLiveTriggers();
  useEffect(() => {
    counts.triggers += 1;
  });
  return <span>triggers {triggers.length}</span>;
}

function EventsProbe() {
  const events = useLiveEvents();
  useEffect(() => {
    counts.events += 1;
  });
  return <span>events {events.length}</span>;
}

function resetCounts() {
  for (const key of Object.keys(counts) as (keyof typeof counts)[]) {
    counts[key] = 0;
  }
}

describe('query selector isolation', () => {
  it('does not re-render consumers when an unrelated query key changes', async () => {
    const { queryClient } = renderWithProviders(
      <>
        <CharactersProbe />
        <WalletProbe />
        <TriggersProbe />
      </>,
    );
    expect(await screen.findByText('characters Bolt')).toBeInTheDocument();
    expect(await screen.findByText('wallet 100')).toBeInTheDocument();
    expect(await screen.findByText('triggers 1')).toBeInTheDocument();
    resetCounts();

    act(() => {
      queryClient.setQueryData(queryKeys.payments, [makePayment()]);
    });
    expect(counts.characters).toBe(0);
    expect(counts.wallet).toBe(0);
    expect(counts.triggers).toBe(0);

    act(() => {
      queryClient.setQueryData(queryKeys.wallet, makeWallet({ balance: 250 }));
    });
    expect(await screen.findByText('wallet 250')).toBeInTheDocument();
    await waitFor(() => expect(counts.wallet).toBeGreaterThan(0));
    expect(counts.characters).toBe(0);
    expect(counts.triggers).toBe(0);

    act(() => {
      queryClient.setQueryData(queryKeys.characters, [
        makeCharacter({ name: 'Pixel' }),
      ]);
    });
    expect(await screen.findByText('characters Pixel')).toBeInTheDocument();
    expect(counts.characters).toBeGreaterThan(0);
    expect(counts.triggers).toBe(0);

    act(() => {
      queryClient.setQueryData(queryKeys.triggers, [
        {
          ...makeLiveTrigger({ id: 'trg-2', event_name: 'Galaxy' }),
          is_enabled: true,
        },
      ]);
    });
    expect(await screen.findByText('triggers 1')).toBeInTheDocument();
    await waitFor(() => expect(counts.triggers).toBeGreaterThan(0));
  });

  it('keeps live events isolated from unrelated state updates', async () => {
    const { queryClient } = renderWithProviders(
      <>
        <EventsProbe />
      </>,
    );
    expect(await screen.findByText('events 1')).toBeInTheDocument();
    resetCounts();

    act(() => {
      queryClient.setQueryData(queryKeys.payments, [makePayment()]);
    });
    expect(counts.events).toBe(0);

    act(() => {
      queryClient.setQueryData(queryKeys.liveEvents, [
        makeLiveEvent({ id: 'evt-1' }),
        makeLiveEvent({ id: 'evt-2', overlay_id: 'ovl-2' }),
      ]);
    });
    expect(await screen.findByText('events 2')).toBeInTheDocument();
    expect(counts.events).toBeGreaterThan(0);
  });
});
