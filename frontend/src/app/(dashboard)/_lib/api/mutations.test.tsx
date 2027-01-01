import { act } from '@testing-library/react';
import { delay, http, HttpResponse } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  makeCharacter,
  makeCollection,
  makeGeneration,
  makeLiveChannel,
  makeOverlay,
  makePayment,
  makeTransaction,
  makeUser,
  makeWallet,
} from '@/shared/test/factories';
import { renderHookWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import {
  useCreateGenerationMutation,
  useCreateOverlayMutation,
  useCreateStarsInvoiceMutation,
  useCreateTriggerMutation,
  useDeleteChannelMutation,
  useDeleteCharacterMutation,
  useDeleteOverlayMutation,
  useRotateIngestTokenMutation,
  useSendTestEventMutation,
  useToggleCollectionCharacterMutation,
  useRetryGenerationMutation,
  useUpdateOverlayMutation,
  useUpdateTriggerMutation,
  useUpdateProfileMutation,
} from './mutations';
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

  afterEach(() => {
    vi.restoreAllMocks();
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
        event_type: 'follow',
        event_key: '  follow  ',
        event_name: '  New follower  ',
        animation_id: null,
        line: '',
        queue_ttl_seconds: 10,
        priority: 5,
        is_enabled: true,
      });
    });
    expect(received[0]).toMatchObject({
      event_key: 'follow',
      event_name: 'New follower',
      line: null,
      queue_ttl_seconds: 10,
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
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/overlays', async ({ request }) => {
        posted.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          makeOverlay({
            id: 'ovl-new',
            character_id: 'char-1',
            channel_id: 'chan-2',
            ingest_token: 'secret-ingest-token',
          }),
          { status: 201 },
        );
      }),
      http.delete(
        '*/api/v1/users/me/overlays/:id',
        () => new HttpResponse(null, { status: 204 }),
      ),
    );
    const create = renderHookWithProviders(() => useCreateOverlayMutation());
    let created: unknown;
    await act(async () => {
      created = await create.result.current.mutateAsync({
        character_id: 'char-1',
        channel_id: 'chan-2',
      });
    });
    expect(posted[0]).toMatchObject({
      character_id: 'char-1',
      channel_id: 'chan-2',
      is_active: true,
    });
    expect(created).toMatchObject({ ingest_token: 'secret-ingest-token' });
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

  it('updates overlay channel, rotates the ingest token and sends test events', async () => {
    const requests: { path: string; body: unknown }[] = [];
    server.use(
      http.patch('*/api/v1/users/me/overlays/:id', async ({ request }) => {
        const body = (await request.json()) as { channel_id?: string };
        requests.push({ path: 'patch', body });
        return HttpResponse.json(
          makeOverlay({ channel_id: body.channel_id ?? 'chan-1' }),
        );
      }),
      http.post('*/api/v1/users/me/overlays/:id/rotate-ingest-token', () => {
        requests.push({ path: 'rotate', body: null });
        return HttpResponse.json(
          makeOverlay({ ingest_token: 'new-ingest-token' }),
        );
      }),
      http.post(
        '*/api/v1/users/me/overlays/:id/test-event',
        async ({ request }) => {
          const body = (await request.json()) as Record<string, unknown>;
          requests.push({ path: 'test-event', body });
          return HttpResponse.json(
            {
              event_id: 'evt-test',
              status: 'queued',
              duplicate: false,
              actions_created: 1,
            },
            { status: 202 },
          );
        },
      ),
    );
    const update = renderHookWithProviders(() => useUpdateOverlayMutation());
    await act(async () => {
      await update.result.current.mutateAsync({
        id: 'ovl-1',
        patch: { channel_id: 'chan-2' },
      });
    });
    expect(requests[0]).toEqual({
      path: 'patch',
      body: { channel_id: 'chan-2' },
    });

    const rotate = renderHookWithProviders(() =>
      useRotateIngestTokenMutation(),
    );
    let rotated: unknown;
    await act(async () => {
      rotated = await rotate.result.current.mutateAsync('ovl-1');
    });
    expect(rotated).toMatchObject({ ingest_token: 'new-ingest-token' });

    const send = renderHookWithProviders(() =>
      useSendTestEventMutation('ovl-1'),
    );
    await act(async () => {
      await send.result.current.mutateAsync({
        type: 'gift',
        event_key: 'rose',
        actor_username: 'viewer',
        quantity: 1,
        coin_value: 1,
      });
    });
    expect(requests[2]).toEqual({
      path: 'test-event',
      body: {
        type: 'gift',
        event_key: 'rose',
        actor_username: 'viewer',
        quantity: 1,
        coin_value: 1,
      },
    });

    await act(async () => {
      await expect(
        send.result.current.mutateAsync({
          type: 'gift',
          event_key: 'rose',
          amount: 5,
        }),
      ).rejects.toThrow();
    });
    expect(requests).toHaveLength(3);
  });

  it('creates and retries generations with the new payloads and refreshes caches', async () => {
    const requests: { path: string; body: unknown }[] = [];
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      if (String(input).includes('/users/me/generations/character')) {
        const form = init?.body as FormData;
        const image = form.get('image');
        requests.push({
          path: 'create-character',
          body: {
            provider: form.get('provider'),
            prompt: form.get('prompt'),
            imageName:
              image && typeof image === 'object' && 'name' in image
                ? String(image.name)
                : null,
            idempotencyKey: new Headers(init?.headers).get('Idempotency-Key'),
          },
        });
        return Promise.resolve(
          HttpResponse.json(
            makeGeneration({
              id: 'gen-new',
              type: 'character',
              provider: 'hunyuan',
              status: 'pending',
              progress: 0,
              input_image_url: null,
              completed_at: null,
            }),
            { status: 201 },
          ),
        );
      }
      return originalFetch(input, init);
    });
    server.use(
      http.post('*/api/v1/users/me/generations', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        requests.push({ path: 'create-animation', body });
        return HttpResponse.json(
          makeGeneration({
            id: 'gen-anim',
            type: 'animation',
            provider: 'hymotion',
            status: 'pending',
            progress: 0,
            completed_at: null,
          }),
          { status: 201 },
        );
      }),
      http.post('*/api/v1/users/me/generations/:id/retry', ({ params }) => {
        requests.push({ path: 'retry', body: params.id });
        return HttpResponse.json(
          makeGeneration({ id: 'gen-retry', status: 'pending', progress: 0 }),
          { status: 201 },
        );
      }),
    );
    const create = renderHookWithProviders(() => useCreateGenerationMutation());
    const invalidate = vi.spyOn(create.queryClient, 'invalidateQueries');
    await act(async () => {
      await create.result.current.mutateAsync({
        type: 'character',
        provider: 'hunyuan',
        prompt: '  Moon robot  ',
        image: new File(['image-bytes'], 'photo.png', { type: 'image/png' }),
        idempotency_key: 'idem-1',
      });
    });
    await act(async () => {
      await create.result.current.mutateAsync({
        type: 'animation',
        prompt: 'Jump for joy',
        character_id: 'char-1',
        duration_seconds: 4,
        clip_name: ' jump_for_joy ',
        is_loop: true,
      });
    });
    expect(requests.slice(0, 2)).toEqual([
      {
        path: 'create-character',
        body: {
          provider: 'hunyuan',
          prompt: 'Moon robot',
          imageName: 'photo.png',
          idempotencyKey: 'idem-1',
        },
      },
      {
        path: 'create-animation',
        body: {
          type: 'animation',
          prompt: 'Jump for joy',
          character_id: 'char-1',
          duration_seconds: 4,
          clip_name: 'jump_for_joy',
          is_loop: true,
        },
      },
    ]);
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.generations,
    });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: queryKeys.wallet });
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.transactions,
    });

    const retry = renderHookWithProviders(() => useRetryGenerationMutation());
    let retried: unknown;
    await act(async () => {
      retried = await retry.result.current.mutateAsync('gen-1');
    });
    expect(requests[2]).toEqual({ path: 'retry', body: 'gen-1' });
    expect(retried).toMatchObject({ id: 'gen-retry', status: 'pending' });
  });
});
