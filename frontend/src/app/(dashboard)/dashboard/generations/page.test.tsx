import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  makeCharacter,
  makeGeneration,
  makeWallet,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import GenerationsPage from './page';

function makeProcessing() {
  return makeGeneration({
    id: 'gen-proc',
    type: 'character',
    provider: 'hunyuan',
    status: 'processing',
    prompt: 'Moon hero',
    progress: 42,
    stage: 'rigging',
    clip_name: null,
    is_loop: null,
    duration_seconds: null,
    credits_spent: 40,
    character_id: null,
    animation_id: null,
    completed_at: null,
    error: null,
  });
}

function makeTimedOut() {
  return makeGeneration({
    id: 'gen-timeout',
    type: 'animation',
    provider: 'hymotion',
    status: 'timed_out',
    prompt: 'Dance loop',
    progress: 80,
    stage: 'synthesizing',
    clip_name: 'dance_loop',
    is_loop: true,
    duration_seconds: 5,
    credits_spent: 25,
    character_id: 'char-1',
    animation_id: null,
    completed_at: null,
    error: 'Worker timed out',
  });
}

function makeCompleted() {
  return makeGeneration({
    id: 'gen-done',
    type: 'animation',
    provider: 'hymotion',
    status: 'completed',
    prompt: 'Completed wave',
    progress: 100,
    stage: 'done',
    clip_name: 'wave',
    is_loop: false,
    duration_seconds: 3,
    credits_spent: 25,
    character_id: 'char-1',
    animation_id: 'anim-1',
    completed_at: '2026-12-30T12:00:00.000Z',
    error: null,
  });
}

function setup(generations: ReturnType<typeof makeGeneration>[]) {
  let state = [...generations];
  const requests: { path: string; id: string }[] = [];
  server.use(
    http.get('*/api/v1/users/me/characters', () =>
      HttpResponse.json([makeCharacter()]),
    ),
    http.get('*/api/v1/users/me/generations', () => HttpResponse.json(state)),
    http.post('*/api/v1/users/me/generations/:id/cancel', ({ params }) => {
      const id = String(params.id);
      requests.push({ path: 'cancel', id });
      state = state.map((item) =>
        item.id === id ? { ...item, status: 'cancelled' as const } : item,
      );
      return HttpResponse.json(
        makeGeneration({ ...makeProcessing(), id, status: 'cancelled' }),
      );
    }),
    http.post('*/api/v1/users/me/generations/:id/retry', ({ params }) => {
      const id = String(params.id);
      requests.push({ path: 'retry', id });
      const retried = makeGeneration({
        id: 'gen-retry',
        type: 'animation',
        provider: 'hymotion',
        status: 'pending',
        prompt: 'Dance loop',
        progress: 0,
        stage: null,
        clip_name: 'dance_loop',
        is_loop: true,
        duration_seconds: 5,
        credits_spent: 25,
        character_id: 'char-1',
        animation_id: null,
        completed_at: null,
        error: null,
      });
      state = [retried, ...state];
      return HttpResponse.json(retried, { status: 201 });
    }),
  );
  return requests;
}

describe('GenerationsPage', () => {
  beforeEach(() => {
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 100 })),
      ),
    );
  });

  it('shows progress, stage, provider labels, clip metadata and filters timed_out', async () => {
    setup([makeProcessing(), makeTimedOut(), makeCompleted()]);
    const user = userEvent.setup();
    renderWithProviders(<GenerationsPage />);

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Generations' }),
    ).toBeInTheDocument();
    const processingCard = (await screen.findAllByRole('listitem')).find(
      (item) => item.textContent?.includes('Moon hero'),
    );
    expect(processingCard).toBeDefined();
    expect(processingCard).toHaveTextContent('Hunyuan 2.1');
    expect(processingCard).toHaveTextContent('Stage: rigging');
    expect(processingCard).toHaveTextContent('42%');
    expect(within(processingCard!).getByRole('progressbar')).toHaveAttribute(
      'aria-valuenow',
      '42',
    );
    expect(processingCard).toHaveTextContent('refund is not guaranteed');

    const timedOutCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('Dance loop'));
    expect(timedOutCard).toHaveTextContent('HyMotion');
    expect(timedOutCard).toHaveTextContent('dance_loop');
    expect(timedOutCard).toHaveTextContent('Loop');
    expect(timedOutCard).toHaveTextContent('5s');
    expect(timedOutCard).toHaveTextContent('Error: Worker timed out');

    const completedCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('Completed wave'));
    expect(
      within(completedCard!).getByRole('link', { name: /Open animations/ }),
    ).toHaveAttribute('href', '/dashboard/animations');

    await user.selectOptions(screen.getByLabelText('Status'), 'timed_out');
    expect(screen.queryByText('Moon hero')).toBeNull();
    expect(screen.getByText('Dance loop')).toBeInTheDocument();
  });

  it('cancels an active generation and retries a terminal one', async () => {
    const requests = setup([makeProcessing(), makeTimedOut()]);
    const user = userEvent.setup();
    renderWithProviders(<GenerationsPage />);

    const processingCard = (await screen.findAllByRole('listitem')).find(
      (item) => item.textContent?.includes('Moon hero'),
    );
    await user.click(
      within(processingCard!).getByRole('button', { name: 'Cancel job' }),
    );
    await user.click(
      within(processingCard!)
        .getAllByRole('button', { name: 'Cancel job' })
        .at(-1)!,
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Generation cancelled.',
    );
    expect(requests[0]).toEqual({ path: 'cancel', id: 'gen-proc' });

    const timedOutCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('Dance loop'));
    await user.click(
      within(timedOutCard!).getByRole('button', { name: 'Retry' }),
    );
    expect(await screen.findByRole('status')).toHaveTextContent(
      'New generation started',
    );
    expect(requests[1]).toEqual({ path: 'retry', id: 'gen-timeout' });
    await waitFor(() =>
      expect(screen.getAllByText('Pending').length).toBeGreaterThan(0),
    );
  });

  it('surfaces cancel conflicts from the API', async () => {
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([makeProcessing()]),
      ),
      http.post('*/api/v1/users/me/generations/:id/cancel', () =>
        HttpResponse.json(
          { detail: 'Generation is still processing' },
          { status: 409 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<GenerationsPage />);
    const card = await screen.findByRole('listitem');
    await user.click(within(card).getByRole('button', { name: 'Cancel job' }));
    await user.click(
      within(card).getAllByRole('button', { name: 'Cancel job' }).at(-1)!,
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Generation is still processing',
    );
  });
});
