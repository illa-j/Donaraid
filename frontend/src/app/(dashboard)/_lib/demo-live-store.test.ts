import { beforeEach, describe, expect, it } from 'vitest';
import {
  advanceDemoLiveEvents,
  endDemoEventsForSession,
  getDemoLiveSnapshot,
  processDemoLiveEvent,
  registerDemoSession,
  resetDemoLiveStoreForTests,
} from './demo-live-store';
import type { Animation, LiveTrigger, StreamSession } from './types';
import { LIVE_EVENT_TIMING } from './config';

const NOW = Date.parse('2026-12-30T12:00:00.000Z');

function makeSession(overrides: Partial<StreamSession> = {}): StreamSession {
  return {
    id: 'sess-1',
    user_id: 'user-1',
    channel_id: 'chan-1',
    overlay_id: 'ovl-1',
    character_id: 'char-1',
    platform: 'tiktok_live',
    external_stream_id: 'demo-1',
    title: 'Live',
    status: 'live',
    started_at: new Date(NOW).toISOString(),
    ended_at: null,
    created_at: new Date(NOW).toISOString(),
    updated_at: new Date(NOW).toISOString(),
    ...overrides,
  };
}

function makeTrigger(overrides: Partial<LiveTrigger> = {}): LiveTrigger {
  return {
    id: 'trg-1',
    user_id: 'user-1',
    character_id: 'char-1',
    platform: 'tiktok_live',
    event_type: 'gift',
    event_key: 'rose',
    event_name: 'Rose',
    animation_id: 'anim-1',
    line: 'Aww, a rose for me?',
    cooldown_seconds: 0,
    priority: 10,
    is_enabled: true,
    created_at: new Date(NOW).toISOString(),
    updated_at: new Date(NOW).toISOString(),
    ...overrides,
  };
}

const animation: Animation = {
  id: 'anim-1',
  character_id: 'char-1',
  name: 'Wave hello',
  description: null,
  file_url: '/characters/bolt.glb',
  duration_ms: 3000,
  created_at: new Date(NOW).toISOString(),
  updated_at: new Date(NOW).toISOString(),
};

describe('demo live store', () => {
  beforeEach(() => {
    window.localStorage.clear();
    resetDemoLiveStoreForTests();
  });

  it('matches triggers and advances received → queued → played', () => {
    const session = makeSession();
    registerDemoSession(session);
    const result = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'rose',
        actor_username: '@mira',
      },
      { session, triggers: [makeTrigger()], animations: [animation] },
      NOW,
    );
    expect(result).toMatchObject({ ok: true, matched: true });
    expect(result.event).toMatchObject({
      status: 'received',
      trigger_id: 'trg-1',
      actor_username: 'mira',
    });
    const meta = getDemoLiveSnapshot().meta[result.event!.id];
    expect(meta).toMatchObject({
      overlayId: 'ovl-1',
      trigger: { id: 'trg-1' },
      animation: { id: 'anim-1' },
    });

    advanceDemoLiveEvents(NOW + LIVE_EVENT_TIMING.queueMs);
    expect(getDemoLiveSnapshot().events[0]?.status).toBe('queued');
    advanceDemoLiveEvents(
      NOW + LIVE_EVENT_TIMING.queueMs + LIVE_EVENT_TIMING.playMs,
    );
    expect(getDemoLiveSnapshot().events[0]?.status).toBe('played');
  });

  it('ignores unmatched events and detects duplicate external IDs', () => {
    const session = makeSession();
    registerDemoSession(session);
    const unmatched = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'galaxy',
      },
      { session, triggers: [makeTrigger()], animations: [animation] },
      NOW,
    );
    expect(unmatched).toMatchObject({ ok: true, matched: false });
    expect(unmatched.event).toMatchObject({
      status: 'ignored',
      trigger_id: null,
    });

    const matched = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'rose',
        external_event_id: 'ext-1',
      },
      { session, triggers: [makeTrigger()], animations: [animation] },
      NOW + 10,
    );
    const duplicate = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'rose',
        external_event_id: 'ext-1',
      },
      { session, triggers: [makeTrigger()], animations: [animation] },
      NOW + 20,
    );
    expect(matched.matched).toBe(true);
    expect(duplicate).toMatchObject({ duplicate: true, ok: true });
  });

  it('enforces cooldown and fails pending events when the session ends', () => {
    const session = makeSession();
    registerDemoSession(session);
    const trigger = makeTrigger({ cooldown_seconds: 5 });
    const first = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'rose',
      },
      { session, triggers: [trigger], animations: [animation] },
      NOW,
    );
    expect(first.matched).toBe(true);

    const second = processDemoLiveEvent(
      {
        session_id: session.id,
        platform: 'tiktok_live',
        event_type: 'gift',
        event_key: 'rose',
      },
      { session, triggers: [trigger], animations: [animation] },
      NOW + 1000,
    );
    expect(second).toMatchObject({ matched: false });
    expect(second.event?.status).toBe('ignored');

    endDemoEventsForSession(session.id, NOW + 500);
    const pending = getDemoLiveSnapshot().events.find(
      (event) => event.id === first.event?.id,
    );
    expect(pending?.status).toBe('failed');
    expect(getDemoLiveSnapshot().activeSessions[session.id]).toBeUndefined();
    expect(
      processDemoLiveEvent(
        {
          session_id: session.id,
          platform: 'tiktok_live',
          event_type: 'gift',
          event_key: 'rose',
        },
        { session, triggers: [trigger], animations: [animation] },
        NOW + 600,
      ),
    ).toMatchObject({ ok: true });
  });
});
