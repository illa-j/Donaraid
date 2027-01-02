'use client';

import { useCallback, useMemo, useSyncExternalStore } from 'react';
import { useQuery } from '@tanstack/react-query';
import { describeOverlaySettings } from '@/app/overlay/_lib/scene-config';
import {
  toAnimation,
  toCharacter,
  toCollection,
  toGeneration,
  toLiveChannel,
  toLiveEvent,
  toLiveExtensionConnection,
  toLiveTrigger,
  toOverlay,
  toPayment,
  toTransaction,
  toUser,
  toWallet,
} from './api/adapters';
import {
  animationsQueryOptions,
  channelsQueryOptions,
  charactersQueryOptions,
  collectionsQueryOptions,
  generationOptionsQueryOptions,
  generationsQueryOptions,
  liveEventsQueryOptions,
  liveExtensionsQueryOptions,
  meQueryOptions,
  overlaysQueryOptions,
  paymentsQueryOptions,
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
  LiveExtensionConnectionDto,
  LiveTriggerDto,
  OverlayDto,
  PaymentDto,
  TransactionDto,
} from './api/schemas';
import {
  ACTIVE_GENERATION_STATUSES,
  parseCharacterRigResult,
  RIG_FALLBACK_ADVICE,
} from './generations';
import {
  getOverlaySettings,
  subscribeOverlaySettings,
} from './overlay-settings-store';
import type {
  Animation,
  Character,
  CharacterGenerationJob,
  Collection,
  DashboardUser,
  Generation,
  GenerationOptions,
  GenerationStatus,
  GenerationType,
  LiveChannel,
  LiveEvent,
  LiveExtensionConnection,
  LiveTrigger,
  Overlay,
  Payment,
  Transaction,
  Wallet,
} from './types';

const EMPTY_GENERATIONS: readonly Generation[] = [];
const EMPTY_EVENTS: readonly LiveEvent[] = [];
const EMPTY_EXTENSION_CONNECTIONS: readonly LiveExtensionConnection[] = [];
const EMPTY_ARRAY: readonly never[] = [];
const EMPTY_CHARACTER_JOBS: readonly CharacterGenerationJob[] = [];
const EMPTY_RECENT_GENERATIONS: readonly {
  readonly id: string;
  readonly type: GenerationType;
  readonly status: GenerationStatus;
  readonly prompt: string;
  readonly creditsSpent: number;
}[] = [];

export interface GenerationStatusEntry {
  readonly id: string;
  readonly status: GenerationStatus;
}

const EMPTY_GENERATION_STATUSES: readonly GenerationStatusEntry[] = [];
const EMPTY_GENERATION_SUMMARY = {
  total: 0,
  active: 0,
  activeCharacterId: null,
} as const;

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
  channelId: '',
} as const;

/**
 * Keeps adapted view objects stable while their DTO is unchanged, so memoized
 * cards do not re-render when an unrelated row in the same list updates.
 */
function memoizeAdapter<TDto extends object, TView>(
  adapter: (dto: TDto) => TView,
): (dto: TDto) => TView {
  const cache = new WeakMap<TDto, TView>();
  return (dto) => {
    const cached = cache.get(dto);
    if (cached !== undefined) return cached;
    const value = adapter(dto);
    cache.set(dto, value);
    return value;
  };
}

const mapCharacter = memoizeAdapter(toCharacter);
const mapAnimation = memoizeAdapter(toAnimation);
const mapCollection = memoizeAdapter(toCollection);
const mapGeneration = memoizeAdapter(toGeneration);
const mapTransaction = memoizeAdapter(toTransaction);
const mapPayment = memoizeAdapter(toPayment);
const mapChannel = memoizeAdapter(toLiveChannel);
const mapTrigger = memoizeAdapter(toLiveTrigger);
const mapLiveEvent = memoizeAdapter(toLiveEvent);
const mapLiveExtensionConnection = memoizeAdapter(toLiveExtensionConnection);

const selectCharacters = (rows: CharacterDto[]): Character[] =>
  rows.map(mapCharacter);
const selectAnimations = (rows: AnimationDto[]): Animation[] =>
  rows.map(mapAnimation);
const selectCollections = (rows: CollectionDto[]): Collection[] =>
  rows.map(mapCollection);
const selectGenerations = (rows: GenerationDto[]): Generation[] =>
  rows.map(mapGeneration);
const selectTransactions = (rows: TransactionDto[]): Transaction[] =>
  rows.map(mapTransaction);
const selectPayments = (rows: PaymentDto[]): Payment[] => rows.map(mapPayment);
const selectChannels = (rows: LiveChannelDto[]): LiveChannel[] =>
  rows.map(mapChannel);
// Overlay DTO adaptation reads local scene settings, so it must not be cached
// by DTO identity.
const selectOverlays = (rows: OverlayDto[]): Overlay[] => rows.map(toOverlay);
const selectTriggers = (rows: LiveTriggerDto[]): LiveTrigger[] =>
  rows.map(mapTrigger);
const selectLiveEvents = (rows: LiveEventDto[]): LiveEvent[] =>
  rows.map(mapLiveEvent);
const selectLiveExtensionConnections = (
  rows: LiveExtensionConnectionDto[],
): LiveExtensionConnection[] => rows.map(mapLiveExtensionConnection);

const selectGenerationStatuses = (
  rows: GenerationDto[],
): GenerationStatusEntry[] =>
  rows.map((row) => ({ id: row.id, status: row.status }));

const selectGenerationSummary = (rows: GenerationDto[]) => {
  let active = 0;
  let activeCharacterId: string | null = null;
  let firstActiveSeen = false;
  for (const row of rows) {
    if (!ACTIVE_GENERATION_STATUSES.has(row.status)) continue;
    active += 1;
    if (!firstActiveSeen) {
      firstActiveSeen = true;
      activeCharacterId = row.character_id ?? null;
    }
  }
  return { total: rows.length, active, activeCharacterId };
};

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

export function useGenerations(): readonly Generation[] {
  return (
    useQuery({ ...generationsQueryOptions, select: selectGenerations }).data ??
    EMPTY_GENERATIONS
  );
}

export function useGenerationStatuses(): readonly GenerationStatusEntry[] {
  return (
    useQuery({ ...generationsQueryOptions, select: selectGenerationStatuses })
      .data ?? EMPTY_GENERATION_STATUSES
  );
}

export function useGenerationSummary(): {
  readonly total: number;
  readonly active: number;
  readonly activeCharacterId: string | null;
} {
  return (
    useQuery({ ...generationsQueryOptions, select: selectGenerationSummary })
      .data ?? EMPTY_GENERATION_SUMMARY
  );
}

export function useRecentGenerations(limit = 4): readonly {
  readonly id: string;
  readonly type: GenerationType;
  readonly status: GenerationStatus;
  readonly prompt: string;
  readonly creditsSpent: number;
}[] {
  const select = useCallback(
    (rows: GenerationDto[]) =>
      rows.slice(0, limit).map((row) => ({
        id: row.id,
        type: row.type,
        status: row.status,
        prompt: row.prompt ?? '',
        creditsSpent: row.credits_spent,
      })),
    [limit],
  );
  return (
    useQuery({ ...generationsQueryOptions, select }).data ??
    EMPTY_RECENT_GENERATIONS
  );
}

export function useCharacterGenerationJobs(
  characterId: string,
): readonly CharacterGenerationJob[] {
  const select = useCallback(
    (rows: GenerationDto[]): CharacterGenerationJob[] => {
      const jobs: CharacterGenerationJob[] = [];
      for (const row of rows) {
        if (row.character_id !== characterId) continue;
        jobs.push({
          id: row.id,
          prompt: row.prompt ?? '',
          status: row.status,
        });
        if (jobs.length === 3) break;
      }
      return jobs;
    },
    [characterId],
  );
  return (
    useQuery({ ...generationsQueryOptions, select }).data ??
    EMPTY_CHARACTER_JOBS
  );
}

export function useCharacterLatestRigError(
  characterId: string | null | undefined,
): string | null {
  const select = useCallback(
    (rows: GenerationDto[]): string | null => {
      if (!characterId) return null;
      for (const row of rows) {
        if (row.type !== 'character' || row.character_id !== characterId) {
          continue;
        }
        const rig = parseCharacterRigResult(row.result?.rig);
        if (rig) return rig.error;
      }
      return null;
    },
    [characterId],
  );
  return useQuery({ ...generationsQueryOptions, select }).data ?? null;
}

export function useCharacterRigError(
  character: Pick<Character, 'id' | 'is_rigged'> | null | undefined,
): string | null {
  const latestError = useCharacterLatestRigError(character?.id);
  if (!character) return null;
  if (latestError) return latestError;
  return character.is_rigged ? null : RIG_FALLBACK_ADVICE;
}

export function useCharacterAnimationCount(characterId: string): number {
  const select = useCallback(
    (rows: AnimationDto[]): number => {
      let count = 0;
      for (const row of rows) {
        if (row.character_id === characterId) count += 1;
      }
      return count;
    },
    [characterId],
  );
  return useQuery({ ...animationsQueryOptions, select }).data ?? 0;
}

export function useGenerationOptions(): GenerationOptions | undefined {
  return useQuery(generationOptionsQueryOptions).data;
}

export function useGenerationOptionsQuery() {
  return useQuery(generationOptionsQueryOptions);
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

export function useLiveTriggers(): readonly LiveTrigger[] {
  return (
    useQuery({ ...triggersQueryOptions, select: selectTriggers }).data ??
    EMPTY_ARRAY
  );
}

export function useLiveEvents(): readonly LiveEvent[] {
  return (
    useQuery({ ...liveEventsQueryOptions, select: selectLiveEvents }).data ??
    EMPTY_EVENTS
  );
}

export function useLiveExtensionConnections(): readonly LiveExtensionConnection[] {
  return (
    useQuery({
      ...liveExtensionsQueryOptions,
      select: selectLiveExtensionConnections,
    }).data ?? EMPTY_EXTENSION_CONNECTIONS
  );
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
  readonly channelId: string;
} {
  const select = useCallback(
    (rows: OverlayDto[]) => {
      const overlay = rows.find((item) => item.id === overlayId);
      if (!overlay) return EMPTY_OVERLAY_META;
      return {
        exists: true,
        token: overlay.token,
        characterId: overlay.character_id,
        channelId: overlay.channel_id,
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

export function useLiveEventStats(): {
  readonly total: number;
  readonly queued: number;
  readonly ignored: number;
  readonly failed: number;
} {
  const events = useLiveEvents();
  return useMemo(() => {
    let queued = 0;
    let ignored = 0;
    let failed = 0;
    for (const event of events) {
      if (event.status === 'received' || event.status === 'queued') queued += 1;
      else if (event.status === 'ignored') ignored += 1;
      else if (event.status === 'failed') failed += 1;
    }
    return { total: events.length, queued, ignored, failed };
  }, [events]);
}
