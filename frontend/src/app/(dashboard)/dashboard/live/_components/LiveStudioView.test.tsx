import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { makeLiveChannel, makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { LiveStudioView } from './LiveStudioView';

describe('LiveStudioView', () => {
  it('shows connected overlays, channels, ingest setup and test events without session controls', async () => {
    server.use(
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json([
          makeOverlay({ id: 'ovl-1', channel_id: 'chan-1' }),
          makeOverlay({ id: 'ovl-2', channel_id: 'chan-2', is_active: false }),
        ]),
      ),
      http.get('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json([
          makeLiveChannel(),
          makeLiveChannel({
            id: 'chan-2',
            platform: 'youtube',
            display_name: 'YouTube Inactive',
            is_active: false,
          }),
        ]),
      ),
    );
    renderWithProviders(<LiveStudioView />);

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Live studio' }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole('heading', { name: 'Overlay in OBS' }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(new RegExp(`/overlay/${'a'.repeat(64)}`)),
    ).toBeInTheDocument();
    expect(screen.getByText('/api/v1/live/ingest')).toBeInTheDocument();

    const select = await screen.findByLabelText('Overlay to inspect');
    expect(select).toHaveValue('ovl-1');
    expect(screen.getAllByText(/Donaraid Live/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/YouTube Inactive/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/1 overlay/).length).toBe(2);
    expect(
      await screen.findByRole('heading', {
        level: 2,
        name: 'Send a test event',
      }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: /Start live session/i }),
    ).toBeNull();
    expect(
      screen.queryByRole('button', { name: /End live session/i }),
    ).toBeNull();
  });
});
