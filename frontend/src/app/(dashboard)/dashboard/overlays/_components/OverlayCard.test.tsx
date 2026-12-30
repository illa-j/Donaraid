import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeLiveChannel, makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { OverlayCard } from './OverlayCard';

describe('OverlayCard', () => {
  it('shows read-only character, edits channel, copies URL and runs token actions', async () => {
    let active = true;
    let channelId = 'chan-1';
    let token = 'a'.repeat(64);
    const overlayId = 'ovl-1';
    server.use(
      http.get('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json([
          makeLiveChannel(),
          makeLiveChannel({
            id: 'chan-2',
            platform: 'youtube',
            display_name: 'YouTube Live',
          }),
        ]),
      ),
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json([
          makeOverlay({
            id: overlayId,
            token,
            channel_id: channelId,
            is_active: active,
          }),
        ]),
      ),
      http.patch('*/api/v1/users/me/overlays/:id', async ({ request }) => {
        const body = (await request.json()) as {
          is_active?: boolean;
          channel_id?: string;
        };
        active = body.is_active ?? active;
        channelId = body.channel_id ?? channelId;
        return HttpResponse.json(
          makeOverlay({
            id: overlayId,
            token,
            channel_id: channelId,
            is_active: active,
          }),
        );
      }),
      http.post('*/api/v1/users/me/overlays/:id/rotate-token', () => {
        token = 'b'.repeat(64);
        return HttpResponse.json(
          makeOverlay({ id: overlayId, token, channel_id: channelId }),
        );
      }),
      http.post('*/api/v1/users/me/overlays/:id/rotate-ingest-token', () =>
        HttpResponse.json(
          makeOverlay({
            id: overlayId,
            token,
            channel_id: channelId,
            ingest_token: 'ingest-rotated',
          }),
        ),
      ),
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
    const onIngestToken = vi.fn();
    renderWithProviders(
      <OverlayCard
        overlayId={overlayId}
        onEdit={vi.fn()}
        onIngestToken={onIngestToken}
      />,
    );

    expect(
      await screen.findByRole('button', { name: 'Customize' }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText('Target character')).toBeDisabled();
    const channelSelect = screen.getByLabelText('Live channel');
    expect(channelSelect).toHaveValue('chan-1');
    await user.selectOptions(channelSelect, 'chan-2');
    await waitFor(() => expect(channelSelect).toHaveValue('chan-2'));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Overlay channel updated.',
    );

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

    await user.click(
      screen.getByRole('button', { name: 'Rotate ingest token' }),
    );
    await user.click(
      screen.getAllByRole('button', { name: 'Rotate ingest token' }).at(-1)!,
    );
    await waitFor(() =>
      expect(onIngestToken).toHaveBeenCalledWith(overlayId, 'ingest-rotated'),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Ingest token rotated.',
    );
    expect(
      screen.getByText('Send a test event', { selector: 'summary' }),
    ).toBeInTheDocument();
  });

  it('deletes immediately after confirm without a session guard', async () => {
    let deleted = false;
    const overlayId = 'ovl-delete';
    server.use(
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json(
          deleted ? [] : [makeOverlay({ id: overlayId, is_active: true })],
        ),
      ),
      http.delete('*/api/v1/users/me/overlays/:id', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<OverlayCard overlayId={overlayId} onEdit={vi.fn()} />);
    await screen.findByRole('button', { name: 'Customize' });
    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete overlay' }));
    await waitFor(() => expect(deleted).toBe(true));
    await waitFor(() =>
      expect(screen.queryByRole('button', { name: 'Customize' })).toBeNull(),
    );
  });
});
