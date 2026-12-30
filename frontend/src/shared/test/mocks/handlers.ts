import { HttpResponse, http } from 'msw';
import {
  makeAnimation,
  makeCharacter,
  makeCollection,
  makeGeneration,
  makeLiveChannel,
  makeLiveEvent,
  makeLiveTrigger,
  makeOverlay,
  makePayment,
  makePublicOverlay,
  makeStreamSession,
  makeTransaction,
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
  http.get('*/api/v1/users/me/generations', () =>
    HttpResponse.json([makeGeneration()]),
  ),
  http.get('*/api/v1/users/me/live-channels', () =>
    HttpResponse.json([makeLiveChannel()]),
  ),
  http.get('*/api/v1/users/me/overlays', () =>
    HttpResponse.json([makeOverlay()]),
  ),
  http.get('*/api/v1/users/me/stream-sessions', () =>
    HttpResponse.json([makeStreamSession()]),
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
