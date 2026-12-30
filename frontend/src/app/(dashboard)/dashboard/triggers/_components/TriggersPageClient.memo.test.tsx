import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import {
  makeAnimation,
  makeCharacter,
  makeLiveTrigger,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { TriggersPageClient } from './TriggersPageClient';

const cardSpy = vi.hoisted(() => vi.fn());

vi.mock('./TriggerCard', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./TriggerCard')>();
  const { memo } = await import('react');
  const TriggerCardSpy = memo(function TriggerCardSpy(
    props: React.ComponentProps<typeof actual.TriggerCard>,
  ) {
    cardSpy(props.trigger.id);
    return <actual.TriggerCard {...props} />;
  });
  return { ...actual, TriggerCard: TriggerCardSpy };
});

describe('TriggersPageClient memo boundaries', () => {
  it('does not re-render an unchanged trigger card while filtering', async () => {
    server.use(
      http.get('*/api/v1/users/me/live-triggers', () =>
        HttpResponse.json([
          makeLiveTrigger({
            id: 'trg-rose',
            event_key: 'rose',
            event_name: 'Rose',
            priority: 10,
          }),
          makeLiveTrigger({
            id: 'trg-galaxy',
            event_key: 'galaxy',
            event_name: 'Galaxy',
            priority: 5,
            line: 'Galaxy incoming',
          }),
        ]),
      ),
      http.get('*/api/v1/users/me/characters', () =>
        HttpResponse.json([makeCharacter()]),
      ),
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json([makeAnimation()]),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<TriggersPageClient />);

    expect(
      await screen.findByRole('heading', { name: 'Rose' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Galaxy' })).toBeInTheDocument();
    expect(cardSpy).toHaveBeenCalledWith('trg-rose');
    expect(cardSpy).toHaveBeenCalledWith('trg-galaxy');
    cardSpy.mockClear();

    await user.type(screen.getByLabelText('Search'), 'galaxy');
    expect(screen.queryByRole('heading', { name: 'Rose' })).toBeNull();
    expect(screen.getByRole('heading', { name: 'Galaxy' })).toBeInTheDocument();
    expect(cardSpy.mock.calls.map(([id]) => id)).not.toContain('trg-galaxy');

    cardSpy.mockClear();
    await user.click(screen.getByRole('button', { name: 'Clear filters' }));
    expect(
      await screen.findByRole('heading', { name: 'Rose' }),
    ).toBeInTheDocument();
    expect(cardSpy.mock.calls.map(([id]) => id)).not.toContain('trg-galaxy');
  });
});
