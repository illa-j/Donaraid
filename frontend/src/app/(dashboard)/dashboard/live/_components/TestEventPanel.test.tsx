import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { makeStreamSession } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { toStreamSession } from '../../../_lib/api/adapters';
import { TestEventPanel } from './TestEventPanel';

describe('TestEventPanel', () => {
  it('previews, sends matched and unmatched demo events through presets', async () => {
    const session = toStreamSession(
      makeStreamSession({
        id: 'sess-test-panel',
        status: 'live',
        external_stream_id: 'test_panel',
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<TestEventPanel session={session} />);

    expect(
      await screen.findByText(/Rose · priority 10 · cooldown 0s/),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Event received from @demo_viewer. Trigger “Rose” matched — sending to the overlay.',
    );

    await user.click(screen.getByRole('button', { name: 'Galaxy' }));
    expect(screen.getByText(/No enabled trigger matches/)).toHaveTextContent(
      'gift:galaxy',
    );
    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Ignored: no enabled trigger matches this event yet.',
    );
  });

  it('switches to subscription events and keeps the event key read-only', async () => {
    const session = toStreamSession(
      makeStreamSession({
        id: 'sess-test-panel-sub',
        status: 'live',
        external_stream_id: 'test_panel_sub',
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<TestEventPanel session={session} />);
    await screen.findByText('Match preview:', { exact: false });

    await user.selectOptions(
      screen.getByLabelText('Event type'),
      'subscription',
    );
    expect(screen.getByLabelText('Event key')).toHaveValue('default');
    expect(screen.getByLabelText('Event key')).toHaveAttribute('readonly');
    expect(screen.getByLabelText('Event name (optional)')).toHaveValue(
      'New follower',
    );
    expect(screen.getByText(/No enabled trigger matches/)).toHaveTextContent(
      'subscription:default',
    );
  });
});
