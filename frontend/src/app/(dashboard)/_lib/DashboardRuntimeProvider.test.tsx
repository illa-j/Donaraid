import { act, screen, waitFor } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeGeneration } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { queryKeys } from './api/queries';
import { DashboardRuntimeProvider } from './DashboardRuntimeProvider';

describe('DashboardRuntimeProvider generation watcher', () => {
  it('invalidates dependent resources when a generation becomes terminal', async () => {
    let status: 'processing' | 'completed' = 'processing';
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([makeGeneration({ id: 'gen-1', status })]),
      ),
    );
    const { queryClient } = renderWithProviders(
      <DashboardRuntimeProvider>
        <div>Runtime child</div>
      </DashboardRuntimeProvider>,
    );
    expect(screen.getByText('Runtime child')).toBeInTheDocument();
    await waitFor(() =>
      expect(queryClient.getQueryData(queryKeys.generations)).toHaveLength(1),
    );
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries');

    status = 'completed';
    act(() => {
      queryClient.setQueryData(queryKeys.generations, [
        makeGeneration({ id: 'gen-1', status: 'completed', progress: 100 }),
      ]);
    });

    await waitFor(() => expect(invalidate).toHaveBeenCalled());
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.characters,
    });
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.animations,
    });
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.triggers,
    });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: queryKeys.wallet });
    expect(invalidate).toHaveBeenCalledWith({
      queryKey: queryKeys.transactions,
    });
  });

  it('does not invalidate when an active generation is still active', async () => {
    server.use(
      http.get('*/api/v1/users/me/generations', () =>
        HttpResponse.json([makeGeneration({ id: 'gen-1', status: 'queued' })]),
      ),
    );
    const { queryClient } = renderWithProviders(
      <DashboardRuntimeProvider>
        <div>Runtime child</div>
      </DashboardRuntimeProvider>,
    );
    await waitFor(() =>
      expect(queryClient.getQueryData(queryKeys.generations)).toHaveLength(1),
    );
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries');
    act(() => {
      queryClient.setQueryData(queryKeys.generations, [
        makeGeneration({ id: 'gen-1', status: 'processing', progress: 10 }),
      ]);
    });
    expect(invalidate).not.toHaveBeenCalled();
  });
});
