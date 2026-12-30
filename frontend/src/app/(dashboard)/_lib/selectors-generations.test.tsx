import { act, screen, waitFor } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { useEffect } from 'react';
import { describe, expect, it } from 'vitest';
import { makeGeneration } from '@/shared/test/factories';
import {
  renderHookWithProviders,
  renderWithProviders,
} from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { queryKeys } from './api/queries';
import { useCharacterGenerationJobs, useGenerations } from './selectors';

describe('generation selectors', () => {
  it('keeps adapted generations stable for unchanged DTOs', async () => {
    const unchanged = makeGeneration({
      id: 'gen-2',
      type: 'animation',
      status: 'completed',
    });
    let changing = makeGeneration({
      id: 'gen-1',
      type: 'character',
      status: 'processing',
      progress: 10,
    });
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([changing, unchanged]),
      ),
    );
    const { result, queryClient } = renderHookWithProviders(() =>
      useGenerations(),
    );
    await waitFor(() => expect(result.current).toHaveLength(2));
    const previousChanging = result.current[0];
    const previousUnchanged = result.current[1];

    changing = { ...changing, progress: 55 };
    await act(async () => {
      await queryClient.refetchQueries({ queryKey: queryKeys.generations });
    });

    await waitFor(() => expect(result.current[0]?.progress).toBe(55));
    expect(result.current[0]).not.toBe(previousChanging);
    expect(result.current[1]).toBe(previousUnchanged);
  });

  it('re-renders character job consumers only when projected job fields change', async () => {
    let renders = 0;
    const first = makeGeneration({
      id: 'gen-char-1',
      type: 'animation',
      character_id: 'char-1',
      status: 'processing',
      progress: 10,
      prompt: 'Wave',
    });
    let polledFirst = first;
    const other = makeGeneration({
      id: 'gen-char-2',
      type: 'animation',
      character_id: 'char-2',
      status: 'processing',
      progress: 10,
      prompt: 'Dance',
    });
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([polledFirst, other]),
      ),
    );

    function JobsProbe() {
      const jobs = useCharacterGenerationJobs('char-1');
      useEffect(() => {
        renders += 1;
      });
      return (
        <span>
          {jobs.map((job) => `${job.id}:${job.status}`).join(',') || 'none'}
        </span>
      );
    }

    const { queryClient } = renderWithProviders(<JobsProbe />);
    expect(
      await screen.findByText('gen-char-1:processing'),
    ).toBeInTheDocument();
    renders = 0;

    polledFirst = { ...first, progress: 80 };
    await act(async () => {
      await queryClient.refetchQueries({ queryKey: queryKeys.generations });
    });
    expect(renders).toBe(0);
    expect(queryClient.getQueryData(queryKeys.generations)).toHaveLength(2);

    act(() => {
      queryClient.setQueryData(queryKeys.generations, [
        { ...first, status: 'completed' as const, progress: 100 },
        other,
      ]);
    });
    expect(await screen.findByText('gen-char-1:completed')).toBeInTheDocument();
    expect(renders).toBeGreaterThan(0);
  });
});
