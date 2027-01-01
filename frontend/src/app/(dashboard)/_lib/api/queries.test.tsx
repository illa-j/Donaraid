import { useQuery } from '@tanstack/react-query';
import { waitFor } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeLiveChannel,
  makeLiveEvent,
  makeOverlay,
  makeUser,
} from '@/shared/test/factories';
import { renderHookWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import {
  generationsQueryOptions,
  meQueryOptions,
  publicOverlayQueryOptions,
  walletQueryOptions,
} from './queries';
import {
  useAnimations,
  useCharacterById,
  useCharacters,
  useGenerationOptions,
  useLiveEventStats,
  useUser,
  useWallet,
} from '../selectors';

describe('query options and selector hooks (MSW)', () => {
  it('loads user, wallet and list resources through the MSW API', async () => {
    const user = renderHookWithProviders(() => useUser());
    expect(user.result.current.first_name).toBe('');
    await waitFor(() => expect(user.result.current.first_name).toBe('Dev'));

    const wallet = renderHookWithProviders(() => useWallet());
    await waitFor(() => expect(wallet.result.current.balance).toBe(100));

    const characters = renderHookWithProviders(() => useCharacters());
    await waitFor(() => expect(characters.result.current).toHaveLength(1));
    expect(characters.result.current[0]).toMatchObject({
      id: 'char-1',
      name: 'Bolt',
    });
  });

  it('surfaces API errors and exposes empty fallbacks for selector hooks', async () => {
    server.use(
      http.get('*/api/v1/users/me', () =>
        HttpResponse.json({ detail: 'Server exploded' }, { status: 500 }),
      ),
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json({ detail: 'Server exploded' }, { status: 500 }),
      ),
    );

    const me = renderHookWithProviders(() => useQuery(meQueryOptions));
    await waitFor(() => expect(me.result.current.isError).toBe(true));
    expect(me.result.current.error).toMatchObject({
      name: 'ApiError',
      status: 500,
      message: 'Server exploded',
    });

    const characters = renderHookWithProviders(() => useCharacters());
    await waitFor(() => expect(characters.result.current).toEqual([]));
  });

  it('derives entity lookups, event stats and public overlay snapshot', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([
          makeCharacter(),
          makeCharacter({ id: 'char-2', name: 'Nova' }),
        ]),
      ),
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json([makeAnimation(), makeAnimation({ id: 'anim-2' })]),
      ),
      http.get('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json([
          makeLiveChannel(),
          makeLiveChannel({ id: 'chan-2', platform: 'youtube' }),
        ]),
      ),
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json([makeOverlay()]),
      ),
      http.get('*/api/v1/users/me/live-events', () =>
        HttpResponse.json([
          makeLiveEvent({ id: 'evt-1', status: 'received' }),
          makeLiveEvent({ id: 'evt-2', status: 'queued' }),
          makeLiveEvent({ id: 'evt-3', status: 'ignored' }),
        ]),
      ),
    );

    const character = renderHookWithProviders(() => ({
      byId: useCharacterById('char-2'),
      animations: useAnimations(),
    }));
    await waitFor(() => {
      expect(character.result.current.byId?.name).toBe('Nova');
      expect(
        character.result.current.animations.some(
          (item) => item.id === 'anim-2',
        ),
      ).toBe(true);
    });

    const stats = renderHookWithProviders(() => useLiveEventStats());
    await waitFor(() =>
      expect(stats.result.current).toEqual({
        total: 3,
        ignored: 1,
        failed: 0,
        queued: 2,
      }),
    );

    const overlay = renderHookWithProviders(() =>
      useQuery(publicOverlayQueryOptions('seed-token')),
    );
    await waitFor(() =>
      expect(overlay.result.current.data?.character.name).toBe('Bolt'),
    );
  });

  it('returns a 404 error for unknown public overlays', async () => {
    const overlay = renderHookWithProviders(() =>
      useQuery(publicOverlayQueryOptions('missing-token')),
    );
    await waitFor(() => expect(overlay.result.current.isError).toBe(true));
    expect(overlay.result.current.error).toMatchObject({
      status: 404,
      message: 'Overlay not found',
    });
  });

  it('loads generation options and polls only active generations', async () => {
    const options = renderHookWithProviders(() => useGenerationOptions());
    await waitFor(() =>
      expect(
        options.result.current?.character_providers.map(
          (provider) => provider.id,
        ),
      ).toEqual(['hunyuan']),
    );
    expect(options.result.current?.character_providers).toHaveLength(1);
    expect(options.result.current?.animation_cost_credits).toBe(25);

    const interval = generationsQueryOptions.refetchInterval as
      ((query: { state: { data?: unknown[] } }) => number | false) | undefined;
    expect(
      interval?.({
        state: { data: [{ status: 'processing' }] },
      }),
    ).toBe(2500);
    expect(
      interval?.({
        state: { data: [{ status: 'completed' }] },
      }),
    ).toBe(false);
  });

  it('loads wallet data with query options directly', async () => {
    const wallet = renderHookWithProviders(() => useQuery(walletQueryOptions));
    await waitFor(() => expect(wallet.result.current.data?.balance).toBe(100));
  });

  it('parses real-shaped user fixtures from the API', async () => {
    server.use(
      http.get('*/api/v1/users/me', () =>
        HttpResponse.json(makeUser({ first_name: 'Nova' })),
      ),
    );
    const user = renderHookWithProviders(() => useQuery(meQueryOptions));
    await waitFor(() =>
      expect(user.result.current.data?.first_name).toBe('Nova'),
    );
  });
});
