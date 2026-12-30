import { beforeEach, describe, expect, it } from 'vitest';
import {
  advanceDemoGenerations,
  cancelDemoGeneration,
  completeDemoGeneration,
  createDemoGeneration,
  failDemoGeneration,
  getDemoGenerationsSnapshot,
  resetDemoGenerationsStoreForTests,
  retryDemoGeneration,
} from './demo-generations-store';
import { GENERATION_TIMING } from './config';

const NOW = Date.parse('2026-12-30T10:00:00.000Z');

describe('demo generations store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetDemoGenerationsStoreForTests();
  });

  it('validates input and balance before creating a job', () => {
    expect(
      createDemoGeneration(
        { type: 'animation', prompt: '', character_id: 'char-1' },
        'user-1',
        100,
        NOW,
      ),
    ).toEqual({ ok: false, error: 'Write a short prompt first.' });
    expect(
      createDemoGeneration(
        { type: 'character', prompt: 'A moon robot' },
        'user-1',
        100,
        NOW,
      ),
    ).toMatchObject({ ok: false });
    expect(
      createDemoGeneration(
        { type: 'animation', prompt: 'Wave', character_id: 'char-1' },
        'user-1',
        0,
        NOW,
      ),
    ).toEqual({
      ok: false,
      error: 'Not enough credits. Animation generation costs 10 credits.',
    });

    const created = createDemoGeneration(
      {
        type: 'animation',
        prompt: 'Wave hello',
        character_id: 'char-1',
      },
      'user-1',
      100,
      NOW,
    );
    expect(created.ok).toBe(true);
    if (created.ok) {
      expect(created.generation).toMatchObject({
        type: 'animation',
        status: 'pending',
        credits_spent: 10,
      });
    }
  });

  it('advances jobs through queue, processing and completion', () => {
    const created = createDemoGeneration(
      {
        type: 'character',
        prompt: 'A moon robot',
        input_image_url: 'data:image/png;base64,a',
      },
      'user-1',
      100,
      NOW,
    );
    expect(created.ok).toBe(true);
    if (!created.ok) return;

    advanceDemoGenerations(NOW + GENERATION_TIMING.queueMs);
    expect(getDemoGenerationsSnapshot().generations[0]?.status).toBe('queued');

    advanceDemoGenerations(
      NOW + GENERATION_TIMING.queueMs + GENERATION_TIMING.processMs,
    );
    expect(getDemoGenerationsSnapshot().generations[0]?.status).toBe(
      'processing',
    );

    advanceDemoGenerations(
      NOW +
        GENERATION_TIMING.queueMs +
        GENERATION_TIMING.processMs +
        GENERATION_TIMING.completeMs,
    );
    expect(getDemoGenerationsSnapshot().generations[0]?.status).toBe(
      'completed',
    );
    expect(getDemoGenerationsSnapshot().pendingCompletions).toEqual([
      created.generation.id,
    ]);

    completeDemoGeneration(created.generation.id, { characterId: 'char-new' });
    const state = getDemoGenerationsSnapshot();
    expect(state.pendingCompletions).toEqual([]);
    expect(state.generations[0]?.character_id).toBe('char-new');
  });

  it('cancels active jobs, rejects finished cancels, retries and marks failures', () => {
    const created = createDemoGeneration(
      { type: 'animation', prompt: 'Spin jump', character_id: 'char-1' },
      'user-1',
      100,
      NOW,
    );
    expect(created.ok).toBe(true);
    if (!created.ok) return;

    const cancelled = cancelDemoGeneration(created.generation.id, NOW + 10);
    expect(cancelled.ok).toBe(true);
    expect(getDemoGenerationsSnapshot().generations[0]?.status).toBe(
      'cancelled',
    );
    expect(cancelDemoGeneration(created.generation.id)).toEqual({
      ok: false,
      error: 'This generation has already finished.',
    });

    const retried = retryDemoGeneration(
      created.generation.id,
      'user-1',
      100,
      NOW + 20,
    );
    expect(retried.ok).toBe(true);
    expect(getDemoGenerationsSnapshot().generations).toHaveLength(2);

    if (retried.ok) {
      failDemoGeneration(retried.generation.id, 'Worker error');
      expect(
        getDemoGenerationsSnapshot().generations.find(
          (item) => item.id === retried.generation.id,
        ),
      ).toMatchObject({ status: 'failed', error: 'Worker error' });
    }
  });

  it('persists jobs to localStorage and rehydrates lazily', () => {
    const created = createDemoGeneration(
      { type: 'animation', prompt: 'Dance', character_id: 'char-1' },
      'user-1',
      100,
      NOW,
    );
    expect(created.ok).toBe(true);
    resetDemoGenerationsStoreForTests();
    expect(getDemoGenerationsSnapshot().generations).toHaveLength(1);
    expect(getDemoGenerationsSnapshot().generations[0]?.prompt).toBe('Dance');
  });
});
