import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  toCharacter,
  toLiveChannel,
  toOverlay,
} from '../../../_lib/api/adapters';
import {
  makeCharacter,
  makeLiveChannel,
  makeLiveExtensionConnection,
  makeOverlay,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { LiveExtensionCard } from './LiveExtensionCard';

function renderCard() {
  return renderWithProviders(
    <LiveExtensionCard
      overlays={[toOverlay(makeOverlay())]}
      channels={[toLiveChannel(makeLiveChannel())]}
      characters={[toCharacter(makeCharacter())]}
    />,
  );
}

describe('LiveExtensionCard', () => {
  it('generates a pairing code and lists paired browsers', async () => {
    let payload: unknown = null;
    server.use(
      http.get('*/api/v1/users/me/live-extensions', () =>
        HttpResponse.json([makeLiveExtensionConnection()]),
      ),
      http.post(
        '*/api/v1/users/me/live-extensions/pairing-codes',
        async ({ request }) => {
          payload = await request.json();
          return HttpResponse.json(
            { code: 'ABCD-EFGH', expires_at: '2026-12-29T10:10:00.000Z' },
            { status: 201 },
          );
        },
      ),
    );
    renderCard();

    expect(
      await screen.findByRole('heading', { name: 'TikTok Live extension' }),
    ).toBeInTheDocument();
    expect(await screen.findByText('Chrome on Mac')).toBeInTheDocument();
    await userEvent
      .setup()
      .click(screen.getByRole('button', { name: /Generate pairing code/i }));

    expect(await screen.findByText('ABCD-EFGH')).toBeInTheDocument();
    expect(payload).toEqual({ overlay_id: 'ovl-1' });
  });

  it('revokes a paired browser connection', async () => {
    let connections = [makeLiveExtensionConnection()];
    server.use(
      http.get('*/api/v1/users/me/live-extensions', () =>
        HttpResponse.json(connections),
      ),
      http.delete(
        '*/api/v1/users/me/live-extensions/:id',
        async ({ params }) => {
          connections = connections.filter((item) => item.id !== params.id);
          return new HttpResponse(null, { status: 204 });
        },
      ),
    );
    renderCard();
    const user = userEvent.setup();

    expect(await screen.findByText('Chrome on Mac')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Revoke' }));
    await user.click(screen.getByRole('button', { name: 'Revoke connection' }));

    expect(
      await screen.findByText('No extension browsers paired yet.'),
    ).toBeInTheDocument();
    expect(screen.queryByText('Chrome on Mac')).toBeNull();
  });
});
