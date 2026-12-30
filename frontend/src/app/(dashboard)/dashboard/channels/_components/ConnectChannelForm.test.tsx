import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { makeLiveChannel } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { ConnectChannelForm } from './ConnectChannelForm';

describe('ConnectChannelForm', () => {
  it('validates required fields and creates a channel through the API', async () => {
    let body: Record<string, unknown> | null = null;
    server.use(
      http.post('*/api/v1/users/me/live-channels', async ({ request }) => {
        body = (await request.json()) as Record<string, unknown>;
        return HttpResponse.json(
          makeLiveChannel({
            id: 'chan-new',
            external_channel_id: String(body.external_channel_id),
            platform: body.platform === 'youtube' ? 'youtube' : 'tiktok_live',
          }),
          { status: 201 },
        );
      }),
    );
    const onNotice = vi.fn();
    const onClearNotice = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(
      <ConnectChannelForm onNotice={onNotice} onClearNotice={onClearNotice} />,
    );

    await user.click(screen.getByRole('button', { name: 'Connect channel' }));
    expect(screen.getByRole('alert')).toHaveTextContent(
      'External channel ID is required',
    );
    expect(body).toBeNull();

    await user.selectOptions(screen.getByLabelText(/Platform/), 'youtube');
    await user.type(screen.getByLabelText(/External channel ID/), 'UC_new_101');
    await user.type(screen.getByLabelText('Display name'), 'New Channel');
    await user.click(screen.getByRole('button', { name: 'Connect channel' }));

    await vi.waitFor(() =>
      expect(onNotice).toHaveBeenCalledWith('YouTube channel connected.'),
    );
    expect(body).toMatchObject({
      platform: 'youtube',
      external_channel_id: 'UC_new_101',
      display_name: 'New Channel',
      is_active: true,
    });
    expect(screen.getByLabelText(/External channel ID/)).toHaveValue('');
  });

  it('shows server errors as an alert', async () => {
    server.use(
      http.post('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json(
          { detail: 'Channel already connected' },
          { status: 409 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(
      <ConnectChannelForm onNotice={vi.fn()} onClearNotice={vi.fn()} />,
    );
    await user.type(
      screen.getByLabelText(/External channel ID/),
      'tt_duplicate',
    );
    await user.click(screen.getByRole('button', { name: 'Connect channel' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Channel already connected',
    );
  });
});
