import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  makeCharacter,
  makeGeneration,
  makeWallet,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AnimationGeneratorForm } from './AnimationGeneratorForm';

describe('AnimationGeneratorForm', () => {
  it('auto-fills clip name from prompt, allows edits and creates an animation generation', async () => {
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/generations', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        posted.push(body);
        return HttpResponse.json(
          makeGeneration({
            id: 'gen-anim',
            type: 'animation',
            provider: 'hymotion',
            status: 'pending',
            progress: 0,
            completed_at: null,
          }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<AnimationGeneratorForm />);

    await user.selectOptions(
      await screen.findByLabelText('Character'),
      'char-1',
    );
    const prompt = screen.getByLabelText('Prompt');
    await user.type(prompt, 'Jump for joy');
    const clipName = screen.getByLabelText(/Clip name/);
    await waitFor(() => expect(clipName).toHaveValue('jump_for_joy'));

    await user.clear(clipName);
    await user.type(clipName, 'custom_jump');
    const duration = screen.getByLabelText(/Duration/);
    await user.clear(duration);
    await user.type(duration, '4');
    await user.click(screen.getByLabelText(/Loop clip/));
    expect(screen.getByText(/25 credits/)).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Generate animation' }),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Animation job started',
    );
    expect(posted[0]).toEqual({
      type: 'animation',
      prompt: 'Jump for joy',
      character_id: 'char-1',
      duration_seconds: 4,
      clip_name: 'custom_jump',
      is_loop: true,
    });
  });

  it('blocks animation generation for unrigged characters and shows the latest rig error', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([makeCharacter({ is_rigged: false })]),
      ),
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
                seed: 42,
                error: 'No hands detected in the reference',
              },
            },
          }),
        ]),
      ),
    );
    renderWithProviders(<AnimationGeneratorForm />);
    await userEvent
      .setup()
      .selectOptions(await screen.findByLabelText('Character'), 'char-1');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No hands detected in the reference',
    );
    expect(
      screen.getByRole('button', { name: 'Generate animation' }),
    ).toBeDisabled();
  });

  it('shows generic rig advice when no rig error is available', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([makeCharacter({ is_rigged: false })]),
      ),
      http.get('*/api/v1/users/me/generations', () => HttpResponse.json([])),
    );
    renderWithProviders(<AnimationGeneratorForm />);
    await userEvent
      .setup()
      .selectOptions(await screen.findByLabelText('Character'), 'char-1');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'humanoid reference in a neutral A/T-pose',
    );
    expect(
      screen.getByRole('button', { name: 'Generate animation' }),
    ).toBeDisabled();
  });

  it('disables generation when credits are insufficient', async () => {
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 10 })),
      ),
    );
    renderWithProviders(<AnimationGeneratorForm />);
    await userEvent
      .setup()
      .selectOptions(await screen.findByLabelText('Character'), 'char-1');
    expect(
      screen.getByRole('button', { name: 'Generate animation' }),
    ).toBeDisabled();
    expect(screen.getByText(/wallet 10 credits/)).toBeInTheDocument();
  });
});

describe('AnimationGeneratorForm API errors', () => {
  it('surfaces backend errors with a top-up link', async () => {
    server.use(
      http.post('*/api/v1/users/me/generations', () =>
        HttpResponse.json(
          {
            detail:
              'Not enough credits in your wallet. This job costs 25 credits.',
          },
          { status: 400 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<AnimationGeneratorForm />);
    await user.selectOptions(
      await screen.findByLabelText('Character'),
      'char-1',
    );
    await user.type(screen.getByLabelText('Prompt'), 'Wave hello');
    await user.click(
      screen.getByRole('button', { name: 'Generate animation' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Not enough credits in your wallet',
    );
    expect(
      screen.getByRole('link', { name: 'Top up credits' }),
    ).toBeInTheDocument();
  });
});
