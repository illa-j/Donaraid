import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeStreamSession } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { GoLiveForm } from './GoLiveForm';

describe('GoLiveForm', () => {
  it('derives summary from selections and starts a live session', async () => {
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/stream-sessions', async ({ request }) => {
        posted.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          makeStreamSession({
            id: 'sess-started',
            status: 'live',
            title: 'Friday chill',
          }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    const onNotice = vi.fn();
    renderWithProviders(<GoLiveForm onNotice={onNotice} />);

    expect(
      await screen.findByRole('option', { name: /TikTok Live/ }),
    ).toBeInTheDocument();
    expect(screen.getByText('Host character')).toBeInTheDocument();
    expect(screen.getByText('1 ready')).toBeInTheDocument();
    expect(screen.queryByText(/No active channel/)).toBeNull();

    await user.selectOptions(screen.getByLabelText(/^Channel/), 'chan-1');
    await user.selectOptions(screen.getByLabelText(/^Overlay/), 'ovl-1');
    await user.type(
      screen.getByLabelText('Stream title (optional)'),
      'Friday chill',
    );
    await user.click(
      screen.getByRole('button', { name: 'Start live session' }),
    );

    await waitFor(() =>
      expect(onNotice).toHaveBeenCalledWith(
        'You are live on TikTok Live as Bolt.',
      ),
    );
    expect(posted[0]).toMatchObject({
      channel_id: 'chan-1',
      overlay_id: 'ovl-1',
      character_id: 'char-1',
      platform: 'tiktok_live',
      title: 'Friday chill',
    });
  });

  it('shows setup warnings, disables submit and surfaces/clears server errors', async () => {
    server.use(
      http.get('*/api/v1/users/me/live-channels', () => HttpResponse.json([])),
      http.get('*/api/v1/users/me/overlays', () => HttpResponse.json([])),
    );
    const { unmount } = renderWithProviders(<GoLiveForm onNotice={vi.fn()} />);
    expect(
      await screen.findByRole('link', { name: 'Connect a channel' }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: 'Create an overlay' }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Start live session' }),
    ).toBeDisabled();
    unmount();

    server.resetHandlers();
    server.use(
      http.post('*/api/v1/users/me/stream-sessions', () =>
        HttpResponse.json({ detail: 'Stream already live' }, { status: 400 }),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<GoLiveForm onNotice={vi.fn()} />);
    await screen.findByRole('option', { name: /TikTok Live/ });
    await user.selectOptions(screen.getByLabelText(/^Channel/), 'chan-1');
    await user.selectOptions(screen.getByLabelText(/^Overlay/), 'ovl-1');
    await user.click(
      screen.getByRole('button', { name: 'Start live session' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Stream already live',
    );
    await user.selectOptions(screen.getByLabelText(/^Channel/), 'chan-1');
    await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
  });
});
