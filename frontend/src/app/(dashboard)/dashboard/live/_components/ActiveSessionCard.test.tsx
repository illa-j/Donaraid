import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeStreamSession } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toStreamSession } from '../../../_lib/api/adapters';
import { ActiveSessionCard } from './ActiveSessionCard';

const session = toStreamSession(
  makeStreamSession({
    id: 'sess-1',
    status: 'live',
    title: 'Friday hangout',
  }),
);

describe('ActiveSessionCard', () => {
  it('copies the overlay URL and ends the session through confirmation', async () => {
    server.use(
      http.patch('*/api/v1/users/me/stream-sessions/:id', () =>
        HttpResponse.json(makeStreamSession({ id: 'sess-1', status: 'ended' })),
      ),
    );
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(window.navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    });
    const onNotice = vi.fn();
    renderWithProviders(
      <ActiveSessionCard session={session} onNotice={onNotice} />,
    );

    expect(await screen.findByText('Friday hangout')).toBeInTheDocument();
    expect(await screen.findByText(/1 event · 1 played/)).toBeInTheDocument();
    expect(screen.getByText('On air')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Copy URL' }));
    await waitFor(() =>
      expect(writeText).toHaveBeenCalledWith(
        expect.stringContaining('/overlay/'),
      ),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Overlay URL copied.',
    );

    await user.click(screen.getByRole('button', { name: 'End live session' }));
    await user.click(screen.getByRole('button', { name: 'End session now' }));
    await waitFor(() =>
      expect(onNotice).toHaveBeenCalledWith(
        'Live session ended. Pending events were marked as failed and will not play.',
      ),
    );
  });

  it('shows end-session errors and clipboard warnings', async () => {
    server.use(
      http.patch('*/api/v1/users/me/stream-sessions/:id', () =>
        HttpResponse.json({ detail: 'Session already ended' }, { status: 400 }),
      ),
    );
    const user = userEvent.setup();
    Object.defineProperty(window.navigator, 'clipboard', {
      value: { writeText: vi.fn().mockRejectedValue(new Error('denied')) },
      configurable: true,
    });
    const onNotice = vi.fn();
    renderWithProviders(
      <ActiveSessionCard session={session} onNotice={onNotice} />,
    );
    expect(await screen.findByText('Friday hangout')).toBeInTheDocument();
    expect(
      await screen.findByRole('button', { name: 'Copy URL' }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Copy URL' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Could not access the clipboard — select and copy the URL manually.',
    );

    await user.click(screen.getByRole('button', { name: 'End live session' }));
    await user.click(screen.getByRole('button', { name: 'End session now' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Session already ended',
    );
    expect(onNotice).not.toHaveBeenCalled();
  });
});
