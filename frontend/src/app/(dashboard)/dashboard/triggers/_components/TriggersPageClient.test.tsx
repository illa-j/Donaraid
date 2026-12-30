import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeLiveTrigger,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { TriggersPageClient } from './TriggersPageClient';

describe('TriggersPageClient', () => {
  it('filters triggers, edits/cancels, toggles and deletes through the API', async () => {
    let enabled = true;
    let deleted = false;
    const rose = () =>
      makeLiveTrigger({
        id: 'trg-rose',
        event_name: 'Rose',
        is_enabled: enabled,
      });
    const galaxy = () =>
      makeLiveTrigger({
        id: 'trg-galaxy',
        event_key: 'galaxy',
        event_name: 'Galaxy',
        priority: 0,
        line: 'Galaxy incoming',
      });
    server.use(
      http.get('*/api/v1/users/me/live-triggers', () =>
        HttpResponse.json(deleted ? [galaxy()] : [rose(), galaxy()]),
      ),
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([makeCharacter()]),
      ),
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json([makeAnimation()]),
      ),
      http.patch('*/api/v1/users/me/live-triggers/:id', async ({ request }) => {
        const body = (await request.json()) as { is_enabled?: boolean };
        if (typeof body.is_enabled === 'boolean') enabled = body.is_enabled;
        return HttpResponse.json({ ...rose(), ...body });
      }),
      http.delete('*/api/v1/users/me/live-triggers/:id', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<TriggersPageClient />);

    expect(
      await screen.findByRole('heading', { name: 'Live triggers', level: 1 }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole('heading', { name: 'Rose' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Galaxy' })).toBeInTheDocument();

    await user.type(screen.getByLabelText('Search'), 'galaxy');
    expect(screen.queryByRole('heading', { name: 'Rose' })).toBeNull();
    expect(screen.getByRole('heading', { name: 'Galaxy' })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Clear filters' }));
    expect(screen.getByRole('heading', { name: 'Rose' })).toBeInTheDocument();

    await user.click(screen.getAllByRole('button', { name: 'Edit' })[0]!);
    expect(screen.getByText(/Editing “Rose”/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Cancel edit' }));
    expect(screen.queryByText(/Editing “Rose”/)).toBeNull();

    await user.click(screen.getAllByRole('button', { name: 'Disable' })[0]!);
    await waitFor(() =>
      expect(screen.getByRole('status')).toHaveTextContent(
        '“Rose” disabled — matching skips it.',
      ),
    );
    expect(screen.getByText('Disabled')).toBeInTheDocument();

    const roseCard = screen
      .getAllByRole('article')
      .find((article) => article.textContent?.includes('Rose'));
    expect(roseCard).toBeDefined();
    await user.click(within(roseCard!).getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete trigger' }));
    await waitFor(() =>
      expect(screen.getByRole('status')).toHaveTextContent(
        '“Rose” deleted. Past events keep their history.',
      ),
    );
    expect(screen.queryByRole('heading', { name: 'Rose' })).toBeNull();
  });
});
