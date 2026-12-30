import { LIVE_EVENT_TIMING } from './config';
import { findMatchingTrigger } from './trigger-matching';
import { EVENT_TYPES, PLATFORMS } from './live';
import type {
  Animation,
  LiveEvent,
  LiveEventResult,
  LiveEventType,
  LiveIncomingEventInput,
  LiveTrigger,
  StreamSession,
} from './types';

const STORAGE_KEY = 'donaraid_demo_live_v1';

export interface DemoLiveEventMeta {
  readonly overlayId: string;
  readonly trigger: LiveTrigger | null;
  readonly animation: Animation | null;
}

export interface DemoLiveState {
  readonly events: LiveEvent[];
  readonly meta: Record<string, DemoLiveEventMeta>;
  readonly activeSessions: Record<string, StreamSession>;
}

const SERVER_STATE: DemoLiveState = {
  events: [],
  meta: {},
  activeSessions: {},
};

let state: DemoLiveState = SERVER_STATE;
let hydrated = false;
let storageAttached = false;
const listeners = new Set<() => void>();

function makeId(prefix: string): string {
  const random =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  return `${prefix}_${random}`;
}

function iso(now: number): string {
  return new Date(now).toISOString();
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === 'object'
    ? (value as Record<string, unknown>)
    : null;
}

function readStoredState(): DemoLiveState {
  if (typeof window === 'undefined') return SERVER_STATE;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return SERVER_STATE;
    const parsed = asRecord(JSON.parse(raw));
    if (!parsed) return SERVER_STATE;
    return {
      events: Array.isArray(parsed.events)
        ? (parsed.events as LiveEvent[])
        : [],
      meta: (asRecord(parsed.meta) as Record<string, DemoLiveEventMeta>) ?? {},
      activeSessions:
        (asRecord(parsed.activeSessions) as Record<string, StreamSession>) ??
        {},
    };
  } catch {
    return SERVER_STATE;
  }
}

function persist(): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore storage quota / private mode errors
  }
}

function notify(): void {
  for (const listener of listeners) listener();
}

function ensureHydrated(): void {
  if (hydrated || typeof window === 'undefined') return;
  hydrated = true;
  state = readStoredState();
  if (!storageAttached) {
    storageAttached = true;
    window.addEventListener('storage', (event: StorageEvent) => {
      if (event.key !== STORAGE_KEY) return;
      state = readStoredState();
      notify();
    });
  }
}

function commit(next: DemoLiveState): void {
  state = next;
  persist();
  notify();
}

export function subscribeDemoLive(listener: () => void): () => void {
  ensureHydrated();
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function getDemoLiveSnapshot(): DemoLiveState {
  ensureHydrated();
  return state;
}

export function getDemoLiveServerSnapshot(): DemoLiveState {
  return SERVER_STATE;
}

export function resetDemoLiveStoreForTests(): void {
  state = SERVER_STATE;
  hydrated = false;
  storageAttached = false;
  listeners.clear();
}

function cleanOptional(value: string | null | undefined): string | null {
  const trimmed = value?.trim() ?? '';
  return trimmed ? trimmed : null;
}

function normalizeEventKey(
  eventType: LiveEventType,
  key: string | null | undefined,
): string {
  if (eventType === 'subscription') return 'default';
  return (key ?? '').trim();
}

function fallbackEventName(eventType: LiveEventType, eventKey: string): string {
  if (eventType === 'subscription') return 'New subscriber';
  if (eventType === 'paid_subscription') return `Membership ${eventKey}`;
  return eventKey;
}

export function registerDemoSession(session: StreamSession): void {
  ensureHydrated();
  if (session.status !== 'live') {
    endDemoSessionRegistration(session.id);
    return;
  }
  const existing = state.activeSessions[session.id];
  if (
    existing &&
    existing.status === session.status &&
    existing.overlay_id === session.overlay_id &&
    existing.updated_at === session.updated_at
  ) {
    return;
  }
  commit({
    ...state,
    activeSessions: { ...state.activeSessions, [session.id]: session },
  });
}

export function syncDemoActiveSessions(
  sessions: readonly StreamSession[],
): void {
  ensureHydrated();
  const next: Record<string, StreamSession> = {};
  for (const session of sessions) {
    if (session.status === 'live') next[session.id] = session;
  }
  const currentIds = Object.keys(state.activeSessions);
  const nextIds = Object.keys(next);
  if (
    currentIds.length === nextIds.length &&
    currentIds.every((id) => {
      const current = state.activeSessions[id];
      const candidate = next[id];
      return (
        current &&
        candidate &&
        current.status === candidate.status &&
        current.overlay_id === candidate.overlay_id &&
        current.updated_at === candidate.updated_at
      );
    })
  ) {
    return;
  }
  commit({ ...state, activeSessions: next });
}

function endDemoSessionRegistration(sessionId: string): void {
  if (!(sessionId in state.activeSessions)) return;
  const next = { ...state.activeSessions };
  delete next[sessionId];
  commit({ ...state, activeSessions: next });
}

export function endDemoEventsForSession(
  sessionId: string,
  now = Date.now(),
): void {
  ensureHydrated();
  const timestamp = iso(now);
  let changed = false;
  const events = state.events.map((event) => {
    if (
      event.session_id === sessionId &&
      (event.status === 'received' || event.status === 'queued')
    ) {
      changed = true;
      return {
        ...event,
        status: 'failed' as const,
        processed_at: timestamp,
        updated_at: timestamp,
      };
    }
    return event;
  });
  const nextSessions = { ...state.activeSessions };
  if (sessionId in nextSessions) {
    changed = true;
    delete nextSessions[sessionId];
  }
  if (!changed) return;
  commit({ ...state, events, activeSessions: nextSessions });
}

export interface DemoEventContext {
  readonly session: StreamSession;
  readonly triggers: readonly LiveTrigger[];
  readonly animations: readonly Animation[];
  readonly existingEvents?: readonly LiveEvent[];
}

function triggerOnCooldown(
  events: readonly LiveEvent[],
  trigger: LiveTrigger,
  now: number,
): boolean {
  if (trigger.cooldown_seconds <= 0) return false;
  let lastOccurred: string | null = null;
  for (const event of events) {
    if (event.trigger_id !== trigger.id) continue;
    if (
      event.status !== 'received' &&
      event.status !== 'queued' &&
      event.status !== 'played'
    ) {
      continue;
    }
    if (!lastOccurred || event.occurred_at > lastOccurred) {
      lastOccurred = event.occurred_at;
    }
  }
  if (!lastOccurred) return false;
  const elapsed = now - Date.parse(lastOccurred);
  return Number.isFinite(elapsed) && elapsed < trigger.cooldown_seconds * 1000;
}

export function processDemoLiveEvent(
  input: LiveIncomingEventInput,
  context: DemoEventContext,
  now = Date.now(),
): LiveEventResult {
  ensureHydrated();
  const { session } = context;
  if (!PLATFORMS.includes(input.platform)) {
    return { ok: false, error: 'Unsupported live platform.' };
  }
  if (!EVENT_TYPES.includes(input.event_type)) {
    return { ok: false, error: 'Unsupported event type.' };
  }
  const eventKey = normalizeEventKey(input.event_type, input.event_key);
  if (!eventKey) return { ok: false, error: 'Event key is required.' };
  if (eventKey.length > 100) {
    return { ok: false, error: 'Event key must be 100 characters or fewer.' };
  }
  const rawEventName = input.event_name?.trim() ?? '';
  if (rawEventName.length > 100) {
    return { ok: false, error: 'Event name must be 100 characters or fewer.' };
  }
  const externalEventId = cleanOptional(input.external_event_id);
  if (externalEventId && externalEventId.length > 255) {
    return {
      ok: false,
      error: 'External event ID must be 255 characters or fewer.',
    };
  }
  if (session.platform !== input.platform) {
    return {
      ok: false,
      error: 'Event platform does not match the live session.',
    };
  }
  const activeSession = state.activeSessions[session.id] ?? session;
  if (activeSession.status !== 'live') {
    return {
      ok: false,
      error:
        'Start a live session on this platform before sending test events.',
    };
  }

  const existingEvents = context.existingEvents
    ? [...context.existingEvents, ...state.events]
    : state.events;
  const matchedSession = { ...session, ...activeSession };
  const externalId = externalEventId ?? `demo_ext_${makeId('evt')}`;
  const duplicate = existingEvents.find(
    (event) =>
      event.session_id === matchedSession.id &&
      event.external_event_id === externalId,
  );
  if (duplicate) {
    return {
      ok: true,
      duplicate: true,
      matched: duplicate.status !== 'ignored' && duplicate.status !== 'failed',
      event: duplicate,
    };
  }

  const trigger = findMatchingTrigger(
    { live_triggers: context.triggers },
    matchedSession.character_id,
    matchedSession.platform,
    input.event_type,
    eventKey,
  );
  const cooldownActive = trigger
    ? triggerOnCooldown(existingEvents, trigger, now)
    : false;
  const matched = Boolean(trigger && !cooldownActive);

  const timestamp = iso(now);
  const username =
    (input.actor_username ?? '').trim().replace(/^@+/, '').slice(0, 255) ||
    'demo_viewer';
  const displayName =
    cleanOptional(input.actor_display_name)?.slice(0, 255) ?? username;
  const eventName =
    rawEventName ||
    trigger?.event_name ||
    fallbackEventName(input.event_type, eventKey);
  const event: LiveEvent = {
    id: makeId('evt'),
    session_id: matchedSession.id,
    platform: input.platform,
    event_type: input.event_type,
    external_event_id: externalId,
    actor_external_id:
      cleanOptional(input.actor_external_id)?.slice(0, 255) ??
      `demo_${username}`,
    actor_username: username,
    actor_display_name: displayName,
    event_key: eventKey,
    event_name: eventName,
    quantity:
      input.quantity ??
      (input.event_type === 'gift' && input.platform === 'tiktok_live'
        ? 1
        : null),
    coin_value: input.coin_value ?? null,
    amount: input.amount ?? null,
    currency:
      cleanOptional(input.currency)?.toUpperCase() ??
      (input.amount != null ? 'USD' : null),
    trigger_id: trigger?.id ?? null,
    status: matched ? 'received' : 'ignored',
    occurred_at: timestamp,
    processed_at: matched ? null : timestamp,
    created_at: timestamp,
    updated_at: timestamp,
  };
  const animation = trigger?.animation_id
    ? (context.animations.find((item) => item.id === trigger.animation_id) ??
      null)
    : null;
  commit({
    ...state,
    events: [event, ...state.events],
    meta: {
      ...state.meta,
      [event.id]: {
        overlayId: matchedSession.overlay_id,
        trigger,
        animation,
      },
    },
  });
  return { ok: true, matched, event };
}

export function advanceDemoLiveEvents(now = Date.now()): void {
  ensureHydrated();
  let changed = false;
  const timestamp = iso(now);
  const events = state.events.map((event) => {
    if (event.status !== 'received' && event.status !== 'queued') return event;
    const elapsed = now - Date.parse(event.updated_at);
    const session = state.activeSessions[event.session_id];
    const meta = state.meta[event.id];
    const playable = Boolean(session?.status === 'live' && meta?.trigger);
    if (event.status === 'received' && elapsed >= LIVE_EVENT_TIMING.queueMs) {
      changed = true;
      return playable
        ? { ...event, status: 'queued' as const, updated_at: timestamp }
        : {
            ...event,
            status: 'failed' as const,
            processed_at: timestamp,
            updated_at: timestamp,
          };
    }
    if (event.status === 'queued' && elapsed >= LIVE_EVENT_TIMING.playMs) {
      changed = true;
      return playable
        ? {
            ...event,
            status: 'played' as const,
            processed_at: timestamp,
            updated_at: timestamp,
          }
        : {
            ...event,
            status: 'failed' as const,
            processed_at: timestamp,
            updated_at: timestamp,
          };
    }
    return event;
  });
  if (!changed) return;
  commit({ ...state, events });
}
