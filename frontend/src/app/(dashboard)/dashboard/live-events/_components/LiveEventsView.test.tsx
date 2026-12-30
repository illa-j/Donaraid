import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import {
  makeCharacter,
  makeLiveChannel,
  makeLiveEvent,
  makeOverlay,
  TEST_DATE,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { LiveEventsView } from './LiveEventsView';

describe('LiveEventsView', () => {
  it('filters by overlay and shows the new event fields without session or trigger columns', async () => {
    server.use(
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([
          makeCharacter(),
          makeCharacter({ id: 'char-2', name: 'Nova' }),
        ]),
      ),
      http.get('*/api/v1/users/me/live-channels', () =>
        HttpResponse.json([
          makeLiveChannel(),
          makeLiveChannel({
            id: 'chan-2',
            platform: 'youtube',
            display_name: 'Donaraid on YouTube',
          }),
        ]),
      ),
      http.get('*/api/v1/users/me/overlays', () =>
        HttpResponse.json([
          makeOverlay({
            id: 'ovl-1',
            character_id: 'char-1',
            channel_id: 'chan-1',
          }),
          makeOverlay({
            id: 'ovl-2',
            character_id: 'char-2',
            channel_id: 'chan-2',
          }),
        ]),
      ),
      http.get('*/api/v1/users/me/live-events', () =>
        HttpResponse.json([
          makeLiveEvent({
            id: 'evt-1',
            overlay_id: 'ovl-1',
            event_type: 'gift',
            event_key: 'rose',
            event_name: 'Rose',
            actor_username: 'mira_tv',
            actor_display_name: 'Mira',
            quantity: 2,
            coin_value: 5,
            status: 'queued',
            occurred_at: TEST_DATE,
          }),
          makeLiveEvent({
            id: 'evt-2',
            overlay_id: 'ovl-2',
            platform: 'youtube',
            event_type: 'paid_follow',
            event_key: 'tier_1',
            event_name: 'Tier 1',
            actor_username: 'nova_fan',
            actor_display_name: null,
            quantity: null,
            coin_value: null,
            amount: '4.99',
            currency: 'USD',
            status: 'ignored',
            occurred_at: '2026-12-30T12:00:00.000Z',
          }),
        ]),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<LiveEventsView />);

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Live events' }),
    ).toBeInTheDocument();
    await screen.findByRole('heading', { name: 'Rose' });
    const roseCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('Rose'));
    expect(roseCard).toHaveTextContent('Bolt · Donaraid Live');
    expect(roseCard).toHaveTextContent('@mira_tv');
    expect(roseCard).toHaveTextContent('×2');
    expect(roseCard).toHaveTextContent('5 coins');
    expect(roseCard).toHaveTextContent('Queued');
    expect(roseCard).toHaveTextContent('rose');
    expect(roseCard).not.toHaveTextContent('Trigger');
    expect(roseCard).not.toHaveTextContent('Session');

    await user.type(screen.getByLabelText('Search'), 'mira');
    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Tier 1' })).toBeNull(),
    );
    expect(screen.getByRole('heading', { name: 'Rose' })).toBeInTheDocument();
    await user.clear(screen.getByLabelText('Search'));
    expect(
      await screen.findByRole('heading', { name: 'Tier 1' }),
    ).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText('Overlay'), 'ovl-2');
    await waitFor(() =>
      expect(screen.queryByText('Rose', { exact: true })).toBeNull(),
    );
    const tierCard = screen
      .getAllByRole('listitem')
      .find((item) => item.textContent?.includes('Tier 1'));
    expect(tierCard).toHaveTextContent('Nova · Donaraid on YouTube');
    expect(tierCard).toHaveTextContent('Paid follow');
    expect(tierCard).toHaveTextContent('USD 4.99');
    expect(tierCard).toHaveTextContent('Ignored');
    expect(tierCard).toHaveTextContent('No enabled trigger matched');
  });
});
