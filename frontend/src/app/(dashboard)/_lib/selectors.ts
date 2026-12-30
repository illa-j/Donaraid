'use client';

import { useCallback, useMemo, useSyncExternalStore } from 'react';
import { useQuery } from '@tanstack/react-query';
import { describeOverlaySettings } from '@/app/overlay/_lib/scene-config';
import { GENERATION_COSTS } from './config';
import {
  toAnimation,
  toCharacter,
  toCollection,
  toGeneration,
  toLiveChannel,
  toLiveEvent,
  toLiveTrigger,
  toOverlay,
  toPayment,
  toStreamSession,
  toTransaction,
  toUser,
  toWallet,
} from './api/adapters';
import {
  animationsQueryOptions,
  channelsQueryOptions,
  charactersQueryOptions,
  collectionsQueryOptions,
  generationsQueryOptions,
  liveEventsQueryOptions,
  meQueryOptions,
  overlaysQueryOptions,
  paymentsQueryOptions,
  sessionsQueryOptions,
  transactionsQueryOptions,
  triggersQueryOptions,
  walletQueryOptions,
} from './api/queries';
import type {
  AnimationDto,
  CharacterDto,
  CollectionDto,
  GenerationDto,
  LiveChannelDto,
  LiveEventDto,
  LiveTriggerDto,
  OverlayDto,
  PaymentDto,
  StreamSessionDto,
  TransactionDto,
} from './api/schemas';
import {
  getDemoGenerationsSnapshot,
  getDemoGenerationsServerSnapshot,
  subscribeDemoGenerations,
} from './demo-generations-store';
import {
  getDemoLiveSnapshot,
  getDemoLiveServerSnapshot,
  subscribeDemoLive,
} from './demo-live-store';
import {
  getOverlaySettings,
  subscribeOverlaySettings,
} from './overlay-settings-store';
import type {
  Animation,
  Character,
  Collection,
  DashboardUser,
  Generation,
  LiveChannel,
  LiveEvent,
  LiveTrigger,
  Overlay,
  Payment,
  StreamSession,
  Transaction,
  Wallet,
} from './types';

const EMPTY_GENERATIONS: readonly Generation[] = [];
const EMPTY_EVENTS: readonly LiveEvent[] = [];
const EMPTY_ARRAY: readonly never[] = [];

const EMPTY_USER: DashboardUser = {
  id: '',
  first_name: '',
  last_name: null,
  username: null,
  language_code: null,
  photo_url: null,
  telegram_linked: false,
  google_linked: false,
  google_email: null,
  created_at: '',
};

const EMPTY_WALLET: Wallet = {
  id: '',
  user_id: '',
  balance: 0,
  updated_at: '',
};

const EMPTY_OVERLAY_META = {
  exists: false,
  token: '',
  characterId: '',
} as const;

const selectCharacters = (rows: CharacterDto[]): Character[] =>
  rows.map(toCharacter);
const selectAnimations = (rows: AnimationDto[]): Animation[] =>
  rows.map(toAnimation);
const selectCollections = (rows: CollectionDto[]): Collection[] =>
  rows.map(toCollection);
const selectGenerations = (rows: GenerationDto[]): Generation[] =>
  rows.map(toGeneration);
const selectTransactions = (rows: TransactionDto[]): Transaction[] =>
  rows.map(toTransaction);
const selectPayments = (rows: PaymentDto[]): Payment[] => rows.map(toPayment);
const selectChannels = (rows: LiveChannelDto[]): LiveChannel[] =>
  rows.map(toLiveChannel);
const selectOverlays = (rows: OverlayDto[]): Overlay[] => rows.map(toOverlay);
const selectSessions = (rows: StreamSessionDto[]): StreamSession[] =>
  rows.map(toStreamSession);
const selectTriggers = (rows: LiveTriggerDto[]): LiveTrigger[] =>
  rows.map(toLiveTrigger);
const selectLiveEvents = (rows: LiveEventDto[]): LiveEvent[] =>
  rows.map(toLiveEvent);

const noopSubscribe = () => () => {};
const getTrue = () => true;
const getFalse = () => false;

export function useHydrated(): boolean {
  return useSyncExternalStore(noopSubscribe, getTrue, getFalse);
}

export function useUser(): DashboardUser {
  return useQuery({ ...meQueryOptions, select: toUser }).data ?? EMPTY_USER;
}

export function useWallet(): Wallet {
  return (
    useQuery({ ...walletQueryOptions, select: toWallet }).data ?? EMPTY_WALLET
  );
}

export function useCharacters(): readonly Character[] {
  return (
    useQuery({ ...charactersQueryOptions, select: selectCharacters }).data ??
    EMPTY_ARRAY
  );
}

export function useAnimations(): readonly Animation[] {
  return (
    useQuery({ ...animationsQueryOptions, select: selectAnimations }).data ??
    EMPTY_ARRAY
  );
}

export function useCollections(): readonly Collection[] {
  return (
    useQuery({ ...collectionsQueryOptions, select: selectCollections }).data ??
    EMPTY_ARRAY
  );
}

const getDemoGenerationsList = () => getDemoGenerationsSnapshot().generations;
const getDemoGenerationsServerList = () =>
  getDemoGenerationsServerSnapshot().generations;

export function useGenerations(): readonly Generation[] {
  const apiGenerations =
    useQuery({ ...generationsQueryOptions, select: selectGenerations }).data ??
    EMPTY_GENERATIONS;
  const demoGenerations = useSyncExternalStore(
    subscribeDemoGenerations,
    getDemoGenerationsList,
    getDemoGenerationsServerList,
  );
  return useMemo(() => {
    if (demoGenerations.length === 0) return apiGenerations;
    const ids = new Set(demoGenerations.map((item) => item.id));
    return [
      ...demoGenerations,
      ...apiGenerations.filter((item) => !ids.has(item.id)),
    ];
  }, [apiGenerations, demoGenerations]);
}

export function useTransactions(): readonly Transaction[] {
  return (
    useQuery({ ...transactionsQueryOptions, select: selectTransactions })
      .data ?? EMPTY_ARRAY
  );
}

export function usePayments(): readonly Payment[] {
  return (
    useQuery({ ...paymentsQueryOptions, select: selectPayments }).data ??
    EMPTY_ARRAY
  );
}

export function useLiveChannels(): readonly LiveChannel[] {
  return (
    useQuery({ ...channelsQueryOptions, select: selectChannels }).data ??
    EMPTY_ARRAY
  );
}

export function useOverlays(): readonly Overlay[] {
  return (
    useQuery({ ...overlaysQueryOptions, select: selectOverlays }).data ??
    EMPTY_ARRAY
  );
}

export function useStreamSessions(): readonly StreamSession[] {
  return (
    useQuery({ ...sessionsQueryOptions, select: selectSessions }).data ??
    EMPTY_ARRAY
  );
}

export function useLiveTriggers(): readonly LiveTrigger[] {
  return (
    useQuery({ ...triggersQueryOptions, select: selectTriggers }).data ??
    EMPTY_ARRAY
  );
}

const getDemoEventsList = () => getDemoLiveSnapshot().events;
const getDemoEventsServerList = () => getDemoLiveServerSnapshot().events;

export function useLiveEvents(): readonly LiveEvent[] {
  const apiEvents =
    useQuery({ ...liveEventsQueryOptions, select: selectLiveEvents }).data ??
    EMPTY_EVENTS;
  const demoEvents = useSyncExternalStore(
    subscribeDemoLive,
    getDemoEventsList,
    getDemoEventsServerList,
  );
  return useMemo(() => {
    if (demoEvents.length === 0) return apiEvents;
    return [...demoEvents, ...apiEvents];
  }, [apiEvents, demoEvents]);
}

export function useGenerationCosts(): typeof GENERATION_COSTS {
  return GENERATION_COSTS;
}

export function useOverlayById(overlayId: string): Overlay | undefined {
  const select = useCallback(
    (rows: OverlayDto[]): Overlay | undefined => {
      const dto = rows.find((item) => item.id === overlayId);
      return dto ? toOverlay(dto) : undefined;
    },
    [overlayId],
  );
  return useQuery({ ...overlaysQueryOptions, select }).data;
}

export function useOverlayByToken(token: string): Overlay | undefined {
  const select = useCallback(
    (rows: OverlayDto[]): Overlay | undefined => {
      const dto = rows.find((item) => item.token === token);
      return dto ? toOverlay(dto) : undefined;
    },
    [token],
  );
  return useQuery({ ...overlaysQueryOptions, select }).data;
}

export function useOverlayMeta(overlayId: string): {
  readonly exists: boolean;
  readonly token: string;
  readonly characterId: string;
} {
  const select = useCallback(
    (rows: OverlayDto[]) => {
      const overlay = rows.find((item) => item.id === overlayId);
      if (!overlay) return EMPTY_OVERLAY_META;
      return {
        exists: true,
        token: overlay.token,
        characterId: overlay.character_id,
      };
    },
    [overlayId],
  );
  return (
    useQuery({ ...overlaysQueryOptions, select }).data ?? EMPTY_OVERLAY_META
  );
}

function useOverlaySettingsSlice<T>(
  overlayId: string,
  token: string | undefined,
  selector: (settings: ReturnType<typeof getOverlaySettings>) => T,
): T {
  const getSnapshot = useCallback(
    () => selector(getOverlaySettings(overlayId, token)),
    [overlayId, token, selector],
  );
  const getServerSnapshot = useCallback(
    () => selector(getOverlaySettings(overlayId)),
    [overlayId, selector],
  );
  return useSyncExternalStore(
    subscribeOverlaySettings,
    getSnapshot,
    getServerSnapshot,
  );
}

const selectOverlayBackground = (
  settings: ReturnType<typeof getOverlaySettings>,
) => settings.background;
const selectOverlayLayout = (settings: ReturnType<typeof getOverlaySettings>) =>
  settings.layout;
const selectOverlayCustomCss = (
  settings: ReturnType<typeof getOverlaySettings>,
) => settings.customCss;
const selectOverlayEffects = (
  settings: ReturnType<typeof getOverlaySettings>,
) => settings.effects;
const selectOverlaySummary = (
  settings: ReturnType<typeof getOverlaySettings>,
) => describeOverlaySettings(settings);
const selectOverlaySettings = (
  settings: ReturnType<typeof getOverlaySettings>,
) => settings;

export function useOverlaySettings(overlayId: string, token?: string) {
  return useOverlaySettingsSlice(overlayId, token, selectOverlaySettings);
}

export function useOverlayBackground(overlayId: string, token?: string) {
  return useOverlaySettingsSlice(overlayId, token, selectOverlayBackground);
}

export function useOverlayLayout(overlayId: string, token?: string) {
  return useOverlaySettingsSlice(overlayId, token, selectOverlayLayout);
}

export function useOverlayCustomCss(overlayId: string, token?: string): string {
  return useOverlaySettingsSlice(overlayId, token, selectOverlayCustomCss);
}

export function useOverlayEffects(overlayId: string, token?: string) {
  return useOverlaySettingsSlice(overlayId, token, selectOverlayEffects);
}

export function useOverlaySummary(overlayId: string, token?: string): string {
  return useOverlaySettingsSlice(overlayId, token, selectOverlaySummary);
}

export function useCharacterById(
  characterId: string | null | undefined,
): Character | undefined {
  const characters = useCharacters();
  return useMemo(
    () =>
      characterId
        ? characters.find((character) => character.id === characterId)
        : undefined,
    [characters, characterId],
  );
}

export function useChannelById(
  channelId: string | null | undefined,
): LiveChannel | undefined {
  const channels = useLiveChannels();
  return useMemo(
    () =>
      channelId
        ? channels.find((channel) => channel.id === channelId)
        : undefined,
    [channels, channelId],
  );
}

export function useHasLiveSession(): boolean {
  const sessions = useStreamSessions();
  return useMemo(
    () => sessions.some((session) => session.status === 'live'),
    [sessions],
  );
}

export function useChannelIsLive(channelId: string): boolean {
  const sessions = useStreamSessions();
  return useMemo(
    () =>
      sessions.some(
        (session) =>
          session.status === 'live' && session.channel_id === channelId,
      ),
    [sessions, channelId],
  );
}

export function useOverlayIsLive(overlayId: string): boolean {
  const sessions = useStreamSessions();
  return useMemo(
    () =>
      sessions.some(
        (session) =>
          session.status === 'live' && session.overlay_id === overlayId,
      ),
    [sessions, overlayId],
  );
}

export function useSessionEventStats(sessionId: string): {
  readonly total: number;
  readonly played: number;
  readonly active: number;
} {
  const events = useLiveEvents();
  return useMemo(() => {
    let total = 0;
    let played = 0;
    let active = 0;
    for (const event of events) {
      if (event.session_id !== sessionId) continue;
      total += 1;
      if (event.status === 'played') played += 1;
      if (event.status === 'received' || event.status === 'queued') active += 1;
    }
    return { total, played, active };
  }, [events, sessionId]);
}

export function useSessionEventCounts(): Readonly<Record<string, number>> {
  const events = useLiveEvents();
  return useMemo(() => {
    const counts: Record<string, number> = {};
    for (const event of events) {
      counts[event.session_id] = (counts[event.session_id] ?? 0) + 1;
    }
    return counts;
  }, [events]);
}

export function useLiveEventStats(): {
  readonly total: number;
  readonly played: number;
  readonly ignored: number;
  readonly failed: number;
  readonly queued: number;
} {
  const events = useLiveEvents();
  return useMemo(() => {
    let played = 0;
    let ignored = 0;
    let failed = 0;
    let queued = 0;
    for (const event of events) {
      if (event.status === 'played') played += 1;
      else if (event.status === 'ignored') ignored += 1;
      else if (event.status === 'failed') failed += 1;
      if (event.status === 'received' || event.status === 'queued') queued += 1;
    }
    return { total: events.length, played, ignored, failed, queued };
  }, [events]);
}
