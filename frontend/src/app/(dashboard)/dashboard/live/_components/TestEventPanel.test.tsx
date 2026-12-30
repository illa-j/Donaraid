import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { makeLiveTrigger, makeOverlay } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { toOverlay } from '../../../_lib/api/adapters';
import { TestEventPanel } from './TestEventPanel';

describe('TestEventPanel', () => {
  it('previews all matching triggers in priority order, sends a test event and reports ignored events', async () => {
    const posted: { id: string; body: Record<string, unknown> }[] = [];
    server.use(
      http.get('*/api/v1/users/me/live-triggers', () =>
        HttpResponse.json([
          makeLiveTrigger({
            id: 'trg-vip',
            event_name: 'Rose VIP',
            priority: 30,
            queue_ttl_seconds: 0,
          }),
          makeLiveTrigger({
            id: 'trg-rose',
            event_name: 'Rose',
            priority: 10,
            queue_ttl_seconds: 60,
          }),
        ]),
      ),
      http.post(
        '*/api/v1/users/me/overlays/:id/test-event',
        async ({ request, params }) => {
          const body = (await request.json()) as Record<string, unknown>;
          posted.push({ id: String(params.id), body });
          if (posted.length === 1) {
            return HttpResponse.json(
              {
                event_id: 'evt-test',
                status: 'queued',
                duplicate: false,
                actions_created: 2,
              },
              { status: 202 },
            );
          }
          return HttpResponse.json(
            {
              event_id: 'evt-ignored',
              status: 'ignored',
              duplicate: false,
              actions_created: 0,
            },
            { status: 202 },
          );
        },
      ),
    );
    const overlay = toOverlay(makeOverlay());
    const user = userEvent.setup();
    renderWithProviders(<TestEventPanel overlay={overlay} />);

    expect(
      await screen.findByText(/2 triggers will queue in priority order/),
    ).toHaveTextContent(
      'Rose VIP (priority 30, no expiry) → Rose (priority 10, TTL 60s)',
    );

    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Event accepted — 2 actions queued for the overlay.',
    );
    expect(screen.getByRole('status')).toHaveTextContent(
      'Matched triggers: “Rose VIP”, “Rose”.',
    );
    expect(posted[0]).toEqual({
      id: 'ovl-1',
      body: expect.objectContaining({
        type: 'gift',
        event_key: 'rose',
        event_name: 'Rose',
        actor_username: 'demo_viewer',
        quantity: 1,
        coin_value: 1,
      }),
    });
    expect(posted[0]?.body).not.toHaveProperty('event_type');
    expect(posted[0]?.body).not.toHaveProperty('platform');

    await user.click(screen.getByRole('button', { name: 'Galaxy' }));
    expect(screen.getByText(/No enabled trigger matches/)).toHaveTextContent(
      'gift:galaxy',
    );
    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Ignored: no enabled trigger matches this event yet.',
    );
    expect(posted[1]?.body).toMatchObject({
      type: 'gift',
      event_key: 'galaxy',
    });
  });

  it('switches event types without locking the key and reports duplicate events', async () => {
    server.use(
      http.post('*/api/v1/users/me/overlays/:id/test-event', () =>
        HttpResponse.json(
          {
            event_id: 'evt-dup',
            status: 'queued',
            duplicate: true,
            actions_created: 0,
          },
          { status: 202 },
        ),
      ),
    );
    const overlay = toOverlay(makeOverlay());
    const user = userEvent.setup();
    renderWithProviders(<TestEventPanel overlay={overlay} />);
    await screen.findByText('Match preview:', { exact: false });

    await user.selectOptions(screen.getByLabelText('Event type'), 'follow');
    expect(screen.getByLabelText('Event key')).toHaveValue('follow');
    expect(screen.getByLabelText('Event key')).not.toHaveAttribute('readonly');
    expect(screen.getByLabelText('Event name (optional)')).toHaveValue(
      'New follower',
    );

    await user.selectOptions(
      screen.getByLabelText('Event type'),
      'paid_follow',
    );
    expect(screen.getByLabelText('Event key')).toHaveValue('paid_follow');
    expect(screen.getByLabelText('Event name (optional)')).toHaveValue(
      'Paid follow',
    );

    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Duplicate event ID — ignored by idempotency.',
    );
  });

  it('shows a channel error when the overlay channel is missing', async () => {
    server.use(
      http.get('*/api/v1/users/me/live-channels', () => HttpResponse.json([])),
    );
    renderWithProviders(<TestEventPanel overlay={toOverlay(makeOverlay())} />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'not bound to an available channel',
    );
  });

  it('surfaces API errors from the test event endpoint', async () => {
    server.use(
      http.post('*/api/v1/users/me/overlays/:id/test-event', () =>
        HttpResponse.json({ detail: 'Overlay is inactive' }, { status: 403 }),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<TestEventPanel overlay={toOverlay(makeOverlay())} />);
    await screen.findByText('Match preview:', { exact: false });
    await user.click(screen.getByRole('button', { name: 'Send test event' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Overlay is inactive',
    );
  });
});
