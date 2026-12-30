import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { makeCharacter } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { DashboardRuntimeProvider } from './DashboardRuntimeProvider';
import { GENERATION_TIMING } from './config';
import {
  advanceDemoGenerations,
  createDemoGeneration,
  getDemoGenerationsSnapshot,
  resetDemoGenerationsStoreForTests,
} from './demo-generations-store';
import { resetDemoLiveStoreForTests } from './demo-live-store';

describe('DashboardRuntimeProvider demo completion', () => {
  it('creates a real character through the API when a demo job completes', async () => {
    window.localStorage.clear();
    resetDemoGenerationsStoreForTests();
    resetDemoLiveStoreForTests();

    const base = Date.now() - 5000;
    const created = createDemoGeneration(
      {
        type: 'character',
        prompt: 'Moon robot',
        input_image_url: 'data:image/png;base64,a',
      },
      'user-1',
      100,
      base,
    );
    expect(created.ok).toBe(true);
    advanceDemoGenerations(base + GENERATION_TIMING.queueMs);
    advanceDemoGenerations(
      base + GENERATION_TIMING.queueMs + GENERATION_TIMING.processMs,
    );
    advanceDemoGenerations(
      base +
        GENERATION_TIMING.queueMs +
        GENERATION_TIMING.processMs +
        GENERATION_TIMING.completeMs,
    );
    expect(getDemoGenerationsSnapshot().pendingCompletions).toHaveLength(1);

    const postedBodies: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/characters', async ({ request }) => {
        postedBodies.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          makeCharacter({
            id: 'char-created',
            name: 'Moon robot',
            is_public: false,
          }),
          { status: 201 },
        );
      }),
    );

    renderWithProviders(
      <DashboardRuntimeProvider>
        <div>Runtime child</div>
      </DashboardRuntimeProvider>,
    );
    expect(screen.getByText('Runtime child')).toBeInTheDocument();

    await waitFor(() => {
      const generation = getDemoGenerationsSnapshot().generations[0];
      expect(generation?.character_id).toBe('char-created');
    });
    expect(postedBodies[0]).toMatchObject({
      name: 'Moon robot',
      is_public: false,
    });
    expect(postedBodies[0]?.model_url).toContain('/characters/bolt.glb');
  });

  it('cleans up its demo ticker interval on unmount', () => {
    const setIntervalSpy = vi.spyOn(window, 'setInterval');
    const clearIntervalSpy = vi.spyOn(window, 'clearInterval');
    const { unmount } = renderWithProviders(
      <DashboardRuntimeProvider>
        <div>Runtime child</div>
      </DashboardRuntimeProvider>,
    );
    expect(setIntervalSpy).toHaveBeenCalledWith(expect.any(Function), 300);
    const timerId = setIntervalSpy.mock.results[0]?.value;
    unmount();
    expect(clearIntervalSpy).toHaveBeenCalledWith(timerId);
    setIntervalSpy.mockRestore();
    clearIntervalSpy.mockRestore();
  });
});
