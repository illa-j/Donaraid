import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { CreateOverlayForm } from './CreateOverlayForm';

describe('CreateOverlayForm', () => {
  it('shows empty state without characters or active channels', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () => HttpResponse.json([])),
    );
    const { unmount } = renderWithProviders(
      <CreateOverlayForm onCreated={vi.fn()} />,
    );
    expect(
      await screen.findByText('No characters available'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: 'New character' }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Generate overlay' }),
    ).toBeNull();
    unmount();
    server.resetHandlers();

    server.use(
      http.get('*/api/v1/users/me/live-channels', () => HttpResponse.json([])),
    );
    renderWithProviders(<CreateOverlayForm onCreated={vi.fn()} />);
    expect(
      await screen.findByText('No active channels available'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: 'Connect a channel' }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Generate overlay' }),
    ).toBeNull();
  });

  it('validates character and channel, creates overlay and returns the one-time ingest token', async () => {
    let mode: 'error' | 'ok' = 'error';
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/overlays', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        if (mode === 'error') {
          return HttpResponse.json(
            { detail: 'Overlay limit reached' },
            { status: 400 },
          );
        }
        posted.push(body);
        return HttpResponse.json(
          makeOverlay({
            id: 'ovl-new',
            character_id: 'char-1',
            channel_id: 'chan-1',
            ingest_token: 'secret-ingest-token',
          }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    const onCreated = vi.fn();
    const onIngestToken = vi.fn();
    renderWithProviders(
      <CreateOverlayForm onCreated={onCreated} onIngestToken={onIngestToken} />,
    );

    expect(
      await screen.findByRole('option', { name: 'Bolt' }),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Generate overlay' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Choose a character for the overlay.',
    );

    await user.selectOptions(screen.getByLabelText(/Character/), 'char-1');
    await user.click(screen.getByRole('button', { name: 'Generate overlay' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Choose an active channel for the overlay.',
    );

    await user.selectOptions(screen.getByLabelText(/Live channel/), 'chan-1');
    await user.click(screen.getByRole('button', { name: 'Generate overlay' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Overlay limit reached',
    );

    mode = 'ok';
    await user.click(screen.getByRole('button', { name: 'Generate overlay' }));
    await waitFor(() =>
      expect(onCreated).toHaveBeenCalledWith(
        'Overlay created. Copy its ingest token now — it will not be shown again.',
      ),
    );
    expect(onIngestToken).toHaveBeenCalledWith(
      'ovl-new',
      'secret-ingest-token',
    );
    expect(posted[0]).toMatchObject({
      character_id: 'char-1',
      channel_id: 'chan-1',
      is_active: true,
    });
  });
});
