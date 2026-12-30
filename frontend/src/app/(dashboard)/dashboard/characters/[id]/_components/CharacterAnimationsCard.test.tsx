import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeGeneration,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toCharacter } from '../../../../_lib/api/adapters';
import { CharacterAnimationsCard } from './CharacterAnimationsCard';

describe('CharacterAnimationsCard', () => {
  beforeEach(() => {
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json({
          id: 'wallet-1',
          user_id: 'user-1',
          balance: 100,
          created_at: null,
          updated_at: null,
        }),
      ),
    );
  });

  it('lists, deletes and starts generating animations for a rigged character', async () => {
    let deleted = false;
    let generations = [
      makeGeneration({
        id: 'gen-existing',
        type: 'animation',
        status: 'pending',
        prompt: 'Wave hello',
        progress: 0,
        completed_at: null,
      }),
    ];
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json(deleted ? [] : [makeAnimation()]),
      ),
      http.delete('*/api/v1/users/me/animations/:id', () => {
        deleted = true;
        return new HttpResponse(null, { status: 204 });
      }),
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json(generations),
      ),
      http.post('*/api/v1/users/me/generations', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        posted.push(body);
        const created = makeGeneration({
          id: 'gen-new',
          type: 'animation',
          provider: 'hymotion',
          status: 'pending',
          prompt: String(body.prompt ?? ''),
          progress: 0,
          completed_at: null,
        });
        generations = [created, ...generations];
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(
      <CharacterAnimationsCard character={toCharacter(makeCharacter())} />,
    );

    expect(
      await screen.findByText(/A friendly wave · 3\.0s · clip wave/),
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
    await waitFor(() =>
      expect(screen.getByLabelText(/Clip name/)).toHaveValue('jump_for_joy'),
    );
    await user.click(
      screen.getByRole('button', { name: 'Generate animation' }),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Animation job started.',
    );
    expect(await screen.findByText('Jump for joy')).toBeInTheDocument();
    expect(screen.getAllByText('Pending').length).toBeGreaterThan(0);
    expect(posted[0]).toMatchObject({
      type: 'animation',
      prompt: 'Jump for joy',
      character_id: 'char-1',
      duration_seconds: 3,
      clip_name: 'jump_for_joy',
      is_loop: false,
    });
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
    await screen.findByText(/A friendly wave/);
    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await user.click(screen.getByRole('button', { name: 'Delete clip' }));
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Delete failed'),
    );
  });

  it('blocks animation generation for an unrigged character using the latest rig error', async () => {
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([
          makeGeneration({
            id: 'gen-char',
            type: 'character',
            provider: 'hunyuan',
            character_id: 'char-1',
            status: 'completed',
            result: {
              rig: {
                ok: false,
                seed: 7,
                error: 'Rigging failed: limbs not found',
              },
            },
          }),
        ]),
      ),
    );
    renderWithProviders(
      <CharacterAnimationsCard
        character={toCharacter(makeCharacter({ is_rigged: false }))}
      />,
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Rigging failed: limbs not found',
    );
    expect(
      screen.getByRole('button', { name: 'Generate animation' }),
    ).toBeDisabled();
  });
});
