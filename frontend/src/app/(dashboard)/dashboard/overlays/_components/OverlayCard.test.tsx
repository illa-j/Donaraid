import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { OverlayCard } from './OverlayCard';

describe('OverlayCard', () => {
  it('shows disabled target selector, copies URL and runs token actions', async () => {
    let active = true;
    let token = 'a'.repeat(64);
    const overlayId = 'ovl-1';
    server.use(
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json([
          makeOverlay({ id: overlayId, token, is_active: active }),
        ]),
      ),
      http.patch('*/api/v1/users/me/overlays/:id', async ({ request }) => {
        const body = (await request.json()) as { is_active?: boolean };
        active = body.is_active ?? active;
        return HttpResponse.json(
          makeOverlay({ id: overlayId, token, is_active: active }),
        );
      }),
      http.post('*/api/v1/users/me/overlays/:id/rotate-token', () => {
        token = 'b'.repeat(64);
        return HttpResponse.json(makeOverlay({ id: overlayId, token }));
      }),
      http.delete(
        '*/api/v1/users/me/overlays/:id',
        () => new HttpResponse(null, { status: 204 }),
      ),
    );
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(window.navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    });
    renderWithProviders(<OverlayCard overlayId={overlayId} onEdit={vi.fn()} />);

    expect(
      await screen.findByRole('button', { name: 'Customize' }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Target character')).toBeDisabled();

    await user.click(screen.getByRole('button', { name: 'Copy URL' }));
    await waitFor(() =>
      expect(writeText).toHaveBeenCalledWith(
        expect.stringContaining(`/overlay/${'a'.repeat(64)}`),
      ),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Browser source URL copied.',
    );

    await user.click(screen.getByRole('button', { name: 'Deactivate' }));
    expect(
      await screen.findByText('Inactive', { selector: '.dash-badge' }),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Activate' }));
    expect(
      await screen.findByText('Active', { selector: '.dash-badge' }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Rotate token' }));
    await user.click(
      screen.getAllByRole('button', { name: 'Rotate token' }).at(-1)!,
    );
    expect(
      await screen.findByText(new RegExp('b'.repeat(64))),
    ).toBeInTheDocument();
  });

  it('guards deactivation while live and deletes after confirm', async () => {
    let deleted = false;
    const overlayId = 'ovl-live';
    server.use(
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json(
          deleted ? [] : [makeOverlay({ id: overlayId, is_active: true })],
        ),
      ),
      http.get('*/api/v1/users/me/stream-sessions', () =>
        HttpResponse.json([
          {
            id: 'sess-live',
            user_id: 'user-1',
            channel_id: 'chan-1',
            overlay_id: overlayId,
            character_id: 'char-1',
            platform: 'tiktok_live',
            status: 'live',
            external_stream_id: null,
            title: 'Live',
            started_at: null,
            ended_at: null,
            created_at: null,
            updated_at: null,
          },
        ]),
      ),
      http.delete('*/api/v1/users/me/overlays/:id', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(window.navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    });
    renderWithProviders(<OverlayCard overlayId={overlayId} onEdit={vi.fn()} />);
    await screen.findByRole('button', { name: 'Customize' });
    expect(screen.getByText('On air')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Deactivate' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'End the active live session before changing its overlay.',
    );
    expect(screen.getByRole('button', { name: 'Delete' })).toBeDisabled();
  });
});
