import { describe, expect, it } from 'vitest';
import {
  toAnimation,
  toLiveEvent,
  toLiveTrigger,
  toStreamSession,
} from '@/app/(dashboard)/_lib/api/adapters';
import type { DemoLiveState } from '@/app/(dashboard)/_lib/demo-live-store';
import {
  makeAnimation,
  makeLiveEvent,
  makeLiveTrigger,
  makeStreamSession,
} from '@/shared/test/factories';
import { createDefaultOverlaySettings } from '../../_lib/scene-config';
import {
  buildPreviewEvent,
  findActiveDemoSession,
  resolveLiveHighlight,
} from './overlay-live-utils';

describe('overlay live utils', () => {
  const liveSession = toStreamSession(
    makeStreamSession({ id: 'sess-live', overlay_id: 'ovl-1', status: 'live' }),
  );
  const emptyState: DemoLiveState = {
    events: [],
    meta: {},
    activeSessions: {
      'sess-ended': toStreamSession(
        makeStreamSession({ id: 'sess-ended', status: 'ended' }),
      ),
      'sess-live': liveSession,
    },
  };

  it('finds the active live session belonging to the overlay', () => {
    expect(findActiveDemoSession(emptyState, 'ovl-1')).toEqual(liveSession);
    expect(findActiveDemoSession(emptyState, 'ovl-2')).toBeNull();
  });

  it('resolves queued events with trigger, animation and reaction', () => {
    const effects = createDefaultOverlaySettings().effects;
    const trigger = toLiveTrigger(makeLiveTrigger());
    const animation = toAnimation(makeAnimation());
    const olderEvent = toLiveEvent(
      makeLiveEvent({
        id: 'evt-old',
        status: 'played',
        trigger_id: trigger.id,
        occurred_at: '2026-12-29T10:00:00.000Z',
      }),
    );
    const queuedEvent = toLiveEvent(
      makeLiveEvent({
        id: 'evt-queued',
        status: 'queued',
        trigger_id: trigger.id,
        occurred_at: '2026-12-29T10:00:05.000Z',
      }),
    );
    const state: DemoLiveState = {
      ...emptyState,
      events: [olderEvent, queuedEvent],
      meta: {
        'evt-old': { overlayId: 'ovl-1', trigger, animation },
        'evt-queued': { overlayId: 'ovl-1', trigger, animation },
      },
    };

    const highlight = resolveLiveHighlight(
      state,
      'ovl-1',
      [animation],
      effects,
    );
    expect(highlight.queuedEvent?.id).toBe('evt-queued');
    expect(highlight.trigger?.id).toBe(trigger.id);
    expect(highlight.animation?.name).toBe('Wave hello');
    expect(highlight.effect).toBe('confetti');

    const otherEffects = {
      ...effects,
      triggerReactions: {
        [trigger.id]: {
          mode: 'cycle' as const,
          effects: ['hearts' as const, 'ring' as const],
        },
      },
    };
    expect(
      resolveLiveHighlight(state, 'ovl-1', [animation], otherEffects).effect,
    ).toBe('ring');
    expect(
      resolveLiveHighlight(state, 'ovl-2', [animation], effects),
    ).toMatchObject({
      queuedEvent: null,
      trigger: null,
      animation: undefined,
      effect: 'none',
    });
  });

  it('builds a queued preview event snapshot', () => {
    const event = buildPreviewEvent(
      'preview_1',
      'youtube',
      'paid_subscription',
      'tier_1',
      null,
      'mira',
      1,
      null,
      4.99,
      'usd',
      'trg-1',
    );
    expect(event).toMatchObject({
      id: 'preview_1',
      session_id: 'preview_session',
      platform: 'youtube',
      event_type: 'paid_subscription',
      event_key: 'tier_1',
      event_name: '',
      actor_username: 'mira',
      actor_display_name: 'mira',
      amount: 4.99,
      currency: 'usd',
      trigger_id: 'trg-1',
      status: 'queued',
    });
    expect(event.occurred_at).toBe(event.created_at);
  });
});
