import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { CreateOverlayForm } from './CreateOverlayForm';

describe('CreateOverlayForm', () => {
  it('shows empty state without characters', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () => HttpResponse.json([])),
    );
    renderWithProviders(<CreateOverlayForm onCreated={vi.fn()} />);
    expect(
      await screen.findByText('No characters available'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('link', { name: 'New character' }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: 'Generate overlay' }),
    ).toBeNull();
  });

  it('validates character, creates overlay, and surfaces then clears server errors', async () => {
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
          makeOverlay({ id: 'ovl-new', character_id: 'char-1' }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    const onCreated = vi.fn();
    renderWithProviders(<CreateOverlayForm onCreated={onCreated} />);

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
      'Overlay limit reached',
    );

    mode = 'ok';
    await user.click(screen.getByRole('button', { name: 'Generate overlay' }));
    await waitFor(() =>
      expect(onCreated).toHaveBeenCalledWith(
        'Overlay created. Copy its browser source URL into OBS, or customize its scene.',
      ),
    );
    expect(posted[0]).toMatchObject({
      character_id: 'char-1',
      is_active: true,
    });
  });
});
