import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeLiveTrigger } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toLiveTrigger } from '../../../_lib/api/adapters';
import { TriggerForm } from './TriggerForm';

describe('TriggerForm', () => {
  it('syncs subscription preset fields, validates actions and creates a trigger', async () => {
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.post('*/api/v1/users/me/live-triggers', async ({ request }) => {
        posted.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          makeLiveTrigger({
            id: 'trg-new',
            event_type: 'subscription',
            event_key: 'default',
          }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    const onSaved = vi.fn();
    const onCancel = vi.fn();
    renderWithProviders(
      <TriggerForm
        trigger={null}
        defaultCharacterId="char-1"
        onSaved={onSaved}
        onCancel={onCancel}
      />,
    );

    expect(await screen.findByLabelText(/Event type/)).toBeInTheDocument();
    await user.selectOptions(
      screen.getByLabelText(/Event type/),
      'subscription',
    );
    const key = screen.getByLabelText(/Event key/);
    expect(key).toHaveValue('default');
    expect(key).toHaveAttribute('readonly');
    expect(screen.getByLabelText(/Event name/)).toHaveValue('New follower');

    await user.click(screen.getByRole('button', { name: 'Create trigger' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Add an animation or a line for the trigger to play.',
    );

    await user.type(screen.getByLabelText('Line'), 'Thanks for following!');
    expect(screen.queryByRole('alert')).toBeNull();
    await user.click(screen.getByRole('button', { name: 'Create trigger' }));
    await waitFor(() =>
      expect(onSaved).toHaveBeenCalledWith('Trigger created.'),
    );
    expect(posted[0]).toMatchObject({
      character_id: 'char-1',
      platform: 'tiktok_live',
      event_type: 'subscription',
      event_key: 'default',
      event_name: 'New follower',
      line: 'Thanks for following!',
      is_enabled: true,
    });
    expect(onCancel).not.toHaveBeenCalled();
  });

  it('renders edit values, calls cancel and clears server errors after edits', async () => {
    server.use(
      http.patch('*/api/v1/users/me/live-triggers/:id', () =>
        HttpResponse.json(
          { detail: 'Could not save trigger' },
          { status: 400 },
        ),
      ),
    );
    const user = userEvent.setup();
    const onCancel = vi.fn();
    const onSaved = vi.fn();
    const trigger = toLiveTrigger(
      makeLiveTrigger({
        id: 'trg-edit',
        event_key: 'rose',
        event_name: 'Rose',
        animation_id: 'anim-1',
        line: 'Aww, a rose for me?',
        cooldown_seconds: 5,
        priority: 3,
        is_enabled: false,
      }),
    );
    renderWithProviders(
      <TriggerForm
        trigger={trigger}
        defaultCharacterId="char-1"
        onSaved={onSaved}
        onCancel={onCancel}
      />,
    );
    expect(await screen.findByText('Edit trigger')).toBeInTheDocument();
    expect(screen.getByLabelText(/Event key/)).toHaveValue('rose');
    expect(screen.getByLabelText(/Event name/)).toHaveValue('Rose');
    expect(screen.getByLabelText('Line')).toHaveValue('Aww, a rose for me?');
    expect(
      screen.getByLabelText(
        'Enabled — include this trigger in live event matching',
      ),
    ).not.toBeChecked();

    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onCancel).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not save trigger',
    );
    await user.type(screen.getByLabelText('Line'), ' Updated');
    await waitFor(() => expect(screen.queryByRole('alert')).toBeNull());
    expect(onSaved).not.toHaveBeenCalled();
  });
});
