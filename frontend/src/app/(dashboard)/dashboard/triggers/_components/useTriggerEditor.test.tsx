import { act, waitFor } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  makeLiveTrigger,
  makeLiveTrigger as makeTrigger,
} from '@/shared/test/factories';
import { renderHookWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toLiveTrigger } from '../../../_lib/api/adapters';
import { useTriggerEditor } from './useTriggerEditor';

describe('useTriggerEditor', () => {
  it('keeps handlers stable and handles edit, save, toggle and delete state', async () => {
    let enabled = true;
    const trigger = toLiveTrigger(makeLiveTrigger({ id: 'trg-1' }));
    server.use(
      http.patch('*/api/v1/users/me/live-triggers/:id', async ({ request }) => {
        const body = (await request.json()) as { is_enabled?: boolean };
        if (typeof body.is_enabled === 'boolean') enabled = body.is_enabled;
        return HttpResponse.json(
          makeTrigger({ id: 'trg-1', is_enabled: enabled }),
        );
      }),
      http.delete(
        '*/api/v1/users/me/live-triggers/:id',
        () => new HttpResponse(null, { status: 204 }),
      ),
    );
    const { result, rerender } = renderHookWithProviders(
      ({ triggers }) => useTriggerEditor(triggers),
      { initialProps: { triggers: [trigger] } },
    );
    const first = result.current;
    rerender({ triggers: [trigger] });

    expect(result.current.handleToggle).toBe(first.handleToggle);
    expect(result.current.handleDelete).toBe(first.handleDelete);
    expect(result.current.handleEdit).toBe(first.handleEdit);
    expect(result.current.resetForm).toBe(first.resetForm);
    expect(result.current.handleSaved).toBe(first.handleSaved);

    act(() => result.current.handleEdit(trigger));
    expect(result.current.editingId).toBe('trg-1');
    expect(result.current.editingTrigger?.id).toBe('trg-1');

    act(() => result.current.handleEdit(trigger));
    expect(result.current.editingId).toBeNull();

    act(() => result.current.handleEdit(trigger));
    act(() => result.current.handleSaved('Trigger saved.'));
    expect(result.current.editingId).toBeNull();
    expect(result.current.notice).toBe('Trigger saved.');
    expect(result.current.actionError).toBeNull();

    act(() => result.current.handleEdit(trigger));
    act(() => result.current.handleToggle(trigger));
    await waitFor(() =>
      expect(result.current.notice).toBe(
        '“Rose” disabled — matching skips it.',
      ),
    );
    expect(result.current.actionError).toBeNull();

    act(() => result.current.handleDelete(trigger));
    await waitFor(() =>
      expect(result.current.notice).toBe(
        '“Rose” deleted. Past events keep their history.',
      ),
    );
    expect(result.current.editingId).toBeNull();
  });
});
