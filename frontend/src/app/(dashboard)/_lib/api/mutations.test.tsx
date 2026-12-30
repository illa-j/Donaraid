import { act } from '@testing-library/react';
import { delay, http, HttpResponse } from 'msw';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  makeCharacter,
  makeCollection,
  makeLiveChannel,
  makeOverlay,
  makePayment,
  makeStreamSession,
  makeTransaction,
  makeUser,
  makeWallet,
} from '@/shared/test/factories';
import { renderHookWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import {
  useCreateOverlayMutation,
  useCreateStarsInvoiceMutation,
  useCreateTriggerMutation,
  useDeleteChannelMutation,
  useDeleteCharacterMutation,
  useDeleteOverlayMutation,
  useEndStreamSessionMutation,
  useStartStreamSessionMutation,
  useToggleCollectionCharacterMutation,
  useUpdateTriggerMutation,
  useUpdateProfileMutation,
} from './mutations';
import {
  getDemoLiveSnapshot,
  resetDemoLiveStoreForTests,
} from '../demo-live-store';
import {
  getOverlaySettings,
  resetOverlaySettingsStoreForTests,
  setOverlaySettings,
} from '../overlay-settings-store';
import {
  useCharacters,
  useLiveChannels,
  usePayments,
  useTransactions,
  useWallet,
} from '../selectors';
import { queryKeys } from './queries';

describe('dashboard mutations (MSW)', () => {
  beforeEach(() => {
    document.cookie = 'donaraid_csrf=csrf-test; path=/';
    window.localStorage.clear();
  });

  it('updates profile through PATCH with CSRF and updates the me cache', async () => {
    let receivedCsrf: string | null = null;
    server.use(
      http.patch('*/api/v1/users/me', async ({ request }) => {
        receivedCsrf = request.headers.get('x-csrf-token');
        const patch = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json({ ...makeUser(), ...patch });
      }),
    );

    const { result, queryClient } = renderHookWithProviders(() =>
      useUpdateProfileMutation(),
    );
    queryClient.setQueryData(queryKeys.me, makeUser());

    await act(async () => {
      await result.current.mutateAsync({
        first_name: 'Nova',
        last_name: '',
        username: 'nova',
        language_code: 'uk',
      });
    });

    expect(receivedCsrf).toBe('csrf-test');
    expect(queryClient.getQueryData(queryKeys.me)).toMatchObject({
      first_name: 'Nova',
      username: 'nova',
    });
  });

  it('optimistically toggles collection membership and rolls back on error', async () => {
    server.use(
      http.get('*/api/v1/users/me/collections', () =>
        HttpResponse.json([makeCollection({ character_ids: [] })]),
      ),
      http.post(
        '*/api/v1/users/me/collections/:collectionId/characters/:characterId',
        async () => {
          await delay(30);
          return HttpResponse.json({ detail: 'No access' }, { status: 404 });
        },
      ),
    );

    const { result, queryClient } = renderHookWithProviders(() =>
      useToggleCollectionCharacterMutation(),
    );
    queryClient.setQueryData(queryKeys.collections, [
      makeCollection({ character_ids: [] }),
    ]);

    let mutationPromise: Promise<unknown>;
    act(() => {
      mutationPromise = result.current.mutateAsync({
        collectionId: 'col-1',
        characterId: 'char-1',
        attach: true,
      });
    });

    // The optimistic update happens synchronously before the request settles.
    expect(
      (
        queryClient.getQueryData(queryKeys.collections) as {
          character_ids: string[];
        }[]
      )[0]?.character_ids,
    ).toEqual(['char-1']);

    await act(async () => {
      await expect(mutationPromise).rejects.toMatchObject({
        status: 404,
        message: 'No access',
      });
    });
    expect(
      (
        queryClient.getQueryData(queryKeys.collections) as {
          character_ids: string[];
        }[]
      )[0]?.character_ids,
    ).toEqual([]);
  });

  it('creates a Telegram Stars invoice and refreshes wallet queries', async () => {
    let invoiceCreated = false;
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: invoiceCreated ? 100 : 0 })),
      ),
      http.get('*/api/v1/users/me/transactions', () =>
        HttpResponse.json(
          invoiceCreated
            ? [makeTransaction({ type: 'top_up', amount: 100 })]
            : [],
        ),
      ),
      http.get('*/api/v1/users/me/payments', () =>
        HttpResponse.json(invoiceCreated ? [makePayment()] : []),
      ),
      http.post('*/api/v1/users/me/payments/stars', async ({ request }) => {
        const body = (await request.json()) as { credits: number };
        invoiceCreated = true;
        return HttpResponse.json(
          {
            payment_id: 'pay-new',
            invoice_link: 'https://t.me/invoice/new',
            stars: body.credits,
            credits: body.credits,
          },
          { status: 201 },
        );
      }),
    );
    const { result } = renderHookWithProviders(() => ({
      wallet: useWallet(),
      transactions: useTransactions(),
      payments: usePayments(),
      create: useCreateStarsInvoiceMutation(),
    }));

    await vi.waitFor(() => expect(result.current.wallet.balance).toBe(0));

    let invoice: unknown;
    await act(async () => {
      invoice = await result.current.create.mutateAsync(100);
    });
    expect(invoice).toMatchObject({
      payment_id: 'pay-new',
      stars: 100,
      credits: 100,
    });
    await vi.waitFor(() => {
      expect(result.current.wallet.balance).toBe(100);
      expect(result.current.transactions[0]?.type).toBe('top_up');
      expect(result.current.payments[0]?.id).toBe('pay-1');
    });
  });

  it('refetches channels after deleting one', async () => {
    let removed = false;
    server.use(
      http.get('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json(removed ? [] : [makeLiveChannel()]),
      ),
      http.delete('*/api/v1/users/me/live-channels/:id', () => {
        removed = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { result } = renderHookWithProviders(() => ({
      channels: useLiveChannels(),
      remove: useDeleteChannelMutation(),
    }));
    await vi.waitFor(() => expect(result.current.channels).toHaveLength(1));
    await act(async () => {
      await result.current.remove.mutateAsync('chan-1');
    });
    await vi.waitFor(() => expect(result.current.channels).toHaveLength(0));
    expect(removed).toBe(true);
  });
  it('refetches dashboard characters after deleting one', async () => {
    let removed = false;
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json(removed ? [] : [makeCharacter()]),
      ),
      http.delete('*/api/v1/users/me/characters/:id', () => {
        removed = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const { result } = renderHookWithProviders(() => ({
      characters: useCharacters(),
      remove: useDeleteCharacterMutation(),
    }));
    await vi.waitFor(() => expect(result.current.characters).toHaveLength(1));
    await act(async () => {
      await result.current.remove.mutateAsync('char-1');
    });
    await vi.waitFor(() => expect(result.current.characters).toHaveLength(0));
    expect(removed).toBe(true);
  });

  it('normalizes trigger payloads and updates triggers', async () => {
    const received: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/live-triggers', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        received.push(body);
        return HttpResponse.json({ id: 'trg-new', ...body }, { status: 201 });
      }),
      http.patch('*/api/v1/users/me/live-triggers/:id', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        received.push(body);
        return HttpResponse.json({ id: 'trg-1', ...body });
      }),
    );
    const create = renderHookWithProviders(() => useCreateTriggerMutation());
    await act(async () => {
      await create.result.current.mutateAsync({
        character_id: 'char-1',
        platform: 'tiktok_live',
        event_type: 'subscription',
        event_key: 'ignored-key',
        event_name: '  New subscriber  ',
        animation_id: null,
        line: '',
        cooldown_seconds: 10,
        priority: 5,
        is_enabled: true,
      });
    });
    expect(received[0]).toMatchObject({
      event_key: 'default',
      event_name: 'New subscriber',
      line: null,
    });

    const update = renderHookWithProviders(() => useUpdateTriggerMutation());
    await act(async () => {
      await update.result.current.mutateAsync({
        id: 'trg-1',
        patch: { is_enabled: false },
      });
    });
    expect(received[1]).toEqual({ is_enabled: false });
  });

  it('initializes local settings on overlay create and removes them on delete', async () => {
    resetOverlaySettingsStoreForTests();
    server.use(
      http.post('*/api/v1/users/me/overlays', () =>
        HttpResponse.json(
          makeOverlay({ id: 'ovl-new', character_id: 'char-1' }),
          { status: 201 },
        ),
      ),
      http.delete(
        '*/api/v1/users/me/overlays/:id',
        () => new HttpResponse(null, { status: 204 }),
      ),
    );
    const create = renderHookWithProviders(() => useCreateOverlayMutation());
    await act(async () => {
      await create.result.current.mutateAsync({ character_id: 'char-1' });
    });
    expect(getOverlaySettings('ovl-new').background.mode).toBe('transparent');

    setOverlaySettings('ovl-new', {
      ...getOverlaySettings('ovl-new'),
      customCss: '.x { color: red; }',
    });
    const remove = renderHookWithProviders(() => useDeleteOverlayMutation());
    await act(async () => {
      await remove.result.current.mutateAsync('ovl-new');
    });
    expect(getOverlaySettings('ovl-new').customCss).toBe('');
  });

  it('registers and ends demo live sessions around stream session mutations', async () => {
    resetDemoLiveStoreForTests();
    server.use(
      http.post('*/api/v1/users/me/stream-sessions', () =>
        HttpResponse.json(
          makeStreamSession({ id: 'sess-new', status: 'live', title: 'Live' }),
          { status: 201 },
        ),
      ),
      http.patch('*/api/v1/users/me/stream-sessions/:id', () =>
        HttpResponse.json(
          makeStreamSession({ id: 'sess-new', status: 'ended' }),
        ),
      ),
    );
    const start = renderHookWithProviders(() =>
      useStartStreamSessionMutation(),
    );
    await act(async () => {
      await start.result.current.mutateAsync({
        channel_id: 'chan-1',
        overlay_id: 'ovl-1',
        character_id: 'char-1',
        platform: 'tiktok_live',
        title: 'Live',
      });
    });
    expect(getDemoLiveSnapshot().activeSessions['sess-new']).toBeDefined();

    const end = renderHookWithProviders(() => useEndStreamSessionMutation());
    await act(async () => {
      await end.result.current.mutateAsync('sess-new');
    });
    expect(getDemoLiveSnapshot().activeSessions['sess-new']).toBeUndefined();
  });
});
