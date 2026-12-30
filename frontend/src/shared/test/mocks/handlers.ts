import { HttpResponse, http } from 'msw';
import {
  makeAnimation,
  makeCharacter,
  makeCollection,
  makeGeneration,
  makeGenerationOptions,
  makeLiveChannel,
  makeLiveEvent,
  makeLiveTrigger,
  makeOverlay,
  makePayment,
  makePublicOverlay,
  makeTransaction,
  makeUploadPresign,
  makeUser,
  makeWallet,
} from '../factories';

export const baseHandlers = [
  http.get('*/api/v1/users/me', () => HttpResponse.json(makeUser())),
  http.patch('*/api/v1/users/me', async ({ request }) => {
    const patch = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json({ ...makeUser(), ...patch });
  }),
  http.get('*/api/v1/users/me/wallet', () => HttpResponse.json(makeWallet())),
  http.get('*/api/v1/users/me/transactions', () =>
    HttpResponse.json([makeTransaction()]),
  ),
  http.get('*/api/v1/users/me/payments', () =>
    HttpResponse.json([makePayment()]),
  ),
  http.get('*/api/v1/users/me/characters', () =>
    HttpResponse.json([makeCharacter()]),
  ),
  http.get('*/api/v1/users/me/animations', () =>
    HttpResponse.json([makeAnimation()]),
  ),
  http.get('*/api/v1/users/me/collections', () =>
    HttpResponse.json([makeCollection()]),
  ),
  http.get('*/api/v1/generations/options', () =>
    HttpResponse.json(makeGenerationOptions()),
  ),
  http.get('*/api/v1/users/me/generations', () =>
    HttpResponse.json([makeGeneration()]),
  ),
  http.post('*/api/v1/users/me/generations', async ({ request }) => {
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json(
      makeGeneration({
        id: 'gen-new',
        type: body.type === 'character' ? 'character' : 'animation',
        status: 'pending',
        prompt: String(body.prompt ?? ''),
        input_image_url:
          typeof body.input_image_url === 'string'
            ? body.input_image_url
            : null,
        character_id:
          typeof body.character_id === 'string' ? body.character_id : null,
        provider:
          body.provider === 'hunyuan' || body.provider === 'hy3d36'
            ? body.provider
            : 'hymotion',
        duration_seconds:
          typeof body.duration_seconds === 'number'
            ? body.duration_seconds
            : null,
        clip_name: typeof body.clip_name === 'string' ? body.clip_name : null,
        is_loop: typeof body.is_loop === 'boolean' ? body.is_loop : null,
        credits_spent: body.type === 'character' ? 40 : 25,
        progress: 0,
        completed_at: null,
      }),
      { status: 201 },
    );
  }),
  http.post('*/api/v1/users/me/generations/:id/cancel', () =>
    HttpResponse.json(makeGeneration({ status: 'cancelled' })),
  ),
  http.post('*/api/v1/users/me/generations/:id/retry', () =>
    HttpResponse.json(
      makeGeneration({ id: 'gen-retry', status: 'pending', progress: 0 }),
      { status: 201 },
    ),
  ),
  http.post('*/api/v1/uploads/presign', async ({ request }) => {
    const body = (await request.json()) as { content_type?: string };
    return HttpResponse.json(
      makeUploadPresign({
        headers: { 'Content-Type': body.content_type ?? 'image/png' },
      }),
      { status: 201 },
    );
  }),
  http.put(
    'https://uploads.example/*',
    () => new HttpResponse(null, { status: 200 }),
  ),
  http.get('*/api/v1/users/me/live-channels', () =>
    HttpResponse.json([makeLiveChannel()]),
  ),
  http.get('*/api/v1/users/me/overlays', () =>
    HttpResponse.json([makeOverlay()]),
  ),
  http.post('*/api/v1/users/me/overlays', async ({ request }) => {
    const body = (await request.json()) as Record<string, unknown>;
    return HttpResponse.json(
      makeOverlay({
        id: 'ovl-new',
        character_id: String(body.character_id ?? 'char-1'),
        channel_id: String(body.channel_id ?? 'chan-1'),
        ingest_token: 'ingest_token_default',
      }),
      { status: 201 },
    );
  }),
  http.post(
    '*/api/v1/users/me/overlays/:id/rotate-ingest-token',
    ({ params }) =>
      HttpResponse.json(
        makeOverlay({
          id: String(params.id),
          ingest_token: 'b'.repeat(64),
        }),
      ),
  ),
  http.post('*/api/v1/users/me/overlays/:id/test-event', () =>
    HttpResponse.json(
      {
        event_id: 'evt-test',
        status: 'queued',
        duplicate: false,
        actions_created: 1,
      },
      { status: 202 },
    ),
  ),
  http.get('*/api/v1/users/me/live-triggers', () =>
    HttpResponse.json([makeLiveTrigger()]),
  ),
  http.get('*/api/v1/users/me/live-events', () =>
    HttpResponse.json([makeLiveEvent()]),
  ),
  http.get('*/api/v1/public/overlays/:token', ({ params }) => {
    if (params.token === 'missing-token') {
      return HttpResponse.json(
        { detail: 'Overlay not found' },
        { status: 404 },
      );
    }
    return HttpResponse.json(makePublicOverlay());
  }),
];
