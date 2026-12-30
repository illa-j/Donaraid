import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it } from 'vitest';
import { makeAnimation, makeCharacter } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toCharacter } from '../../../../_lib/api/adapters';
import { resetDemoGenerationsStoreForTests } from '../../../../_lib/demo-generations-store';
import { CharacterAnimationsCard } from './CharacterAnimationsCard';

describe('CharacterAnimationsCard', () => {
  beforeEach(() => {
    resetDemoGenerationsStoreForTests();
  });

  it('lists, deletes and starts generating animations for the character', async () => {
    let deleted = false;
    server.use(
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json(deleted ? [] : [makeAnimation()]),
      ),
      http.delete('*/api/v1/users/me/animations/:id', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(
      <CharacterAnimationsCard character={toCharacter(makeCharacter())} />,
    );

    expect(
      await screen.findByText('A friendly wave · 3.0s'),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/1 animation linked to Bolt\./),
    ).toBeInTheDocument();
    expect(screen.getByText('Jobs for this character')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete clip' }));
    expect(await screen.findByText('No animations yet')).toBeInTheDocument();

    await user.type(
      screen.getByLabelText('Generate a new animation'),
      'Jump for joy',
    );
    await user.click(
      screen.getByRole('button', { name: 'Generate animation' }),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Animation job started.',
    );
    expect(await screen.findByText('Jump for joy')).toBeInTheDocument();
    expect(screen.getByText('Pending')).toBeInTheDocument();
  });

  it('surfaces API errors when deleting fails', async () => {
    server.use(
      http.delete('*/api/v1/users/me/animations/:id', () =>
        HttpResponse.json({ detail: 'Delete failed' }, { status: 500 }),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(
      <CharacterAnimationsCard character={toCharacter(makeCharacter())} />,
    );
    await screen.findByText('A friendly wave · 3.0s');
    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete clip' }));
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Delete failed'),
    );
  });
});
