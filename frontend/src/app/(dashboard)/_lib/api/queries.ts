import { queryOptions, useQuery } from '@tanstack/react-query';
import { z } from 'zod';
import { apiGet } from '@/shared/api/client';
import { toGenerationOptions } from './adapters';
import type { GenerationOptions } from '../types';
import {
  animationDtoSchema,
  characterDtoSchema,
  collectionDtoSchema,
  generationDtoSchema,
  generationOptionsDtoSchema,
  liveChannelDtoSchema,
  liveEventDtoSchema,
  liveExtensionConnectionDtoSchema,
  liveTriggerDtoSchema,
  overlayDtoSchema,
  paymentDtoSchema,
  publicOverlayDtoSchema,
  transactionDtoSchema,
  userDtoSchema,
  walletDtoSchema,
  type AnimationDto,
  type CharacterDto,
  type CollectionDto,
  type GenerationDto,
  type LiveChannelDto,
  type LiveEventDto,
  type LiveExtensionConnectionDto,
  type LiveTriggerDto,
  type OverlayDto,
  type PaymentDto,
  type PublicOverlayDto,
  type TransactionDto,
  type UserDto,
  type WalletDto,
} from './schemas';

const LIST_QUERY = { limit: 500 } as const;

export const queryKeys = {
  dashboard: ['dashboard'] as const,
  me: ['dashboard', 'me'] as const,
  wallet: ['dashboard', 'wallet'] as const,
  transactions: ['dashboard', 'transactions'] as const,
  payments: ['dashboard', 'payments'] as const,
  characters: ['dashboard', 'characters'] as const,
  animations: ['dashboard', 'animations'] as const,
  collections: ['dashboard', 'collections'] as const,
  generations: ['dashboard', 'generations'] as const,
  generationOptions: ['dashboard', 'generation-options'] as const,
  channels: ['dashboard', 'channels'] as const,
  overlays: ['dashboard', 'overlays'] as const,
  triggers: ['dashboard', 'triggers'] as const,
  liveEvents: ['dashboard', 'live-events'] as const,
  liveExtensions: ['dashboard', 'live-extensions'] as const,
  publicOverlay: (token: string) => ['public-overlay', token] as const,
} as const;

async function fetchList<T>(
  path: string,
  itemSchema: z.ZodType<T>,
  query?: Record<string, string | number | boolean>,
): Promise<T[]> {
  const data = await apiGet<unknown>(path, { query });
  return z.array(itemSchema).parse(data);
}

export const meQueryOptions = queryOptions({
  queryKey: queryKeys.me,
  queryFn: async (): Promise<UserDto> =>
    userDtoSchema.parse(await apiGet('/users/me')),
  retry: false,
});

export const walletQueryOptions = queryOptions({
  queryKey: queryKeys.wallet,
  queryFn: async (): Promise<WalletDto> =>
    walletDtoSchema.parse(await apiGet('/users/me/wallet')),
});

export const transactionsQueryOptions = queryOptions({
  queryKey: queryKeys.transactions,
  queryFn: (): Promise<TransactionDto[]> =>
    fetchList('/users/me/transactions', transactionDtoSchema, LIST_QUERY),
});

export const paymentsQueryOptions = queryOptions({
  queryKey: queryKeys.payments,
  queryFn: (): Promise<PaymentDto[]> =>
    fetchList('/users/me/payments', paymentDtoSchema, LIST_QUERY),
  refetchInterval: (query) =>
    query.state.data?.some((payment) => payment.status === 'pending')
      ? 3000
      : false,
});

export const charactersQueryOptions = queryOptions({
  queryKey: queryKeys.characters,
  queryFn: (): Promise<CharacterDto[]> =>
    fetchList('/users/me/characters', characterDtoSchema, LIST_QUERY),
});

export const animationsQueryOptions = queryOptions({
  queryKey: queryKeys.animations,
  queryFn: (): Promise<AnimationDto[]> =>
    fetchList('/users/me/animations', animationDtoSchema, LIST_QUERY),
});

export const collectionsQueryOptions = queryOptions({
  queryKey: queryKeys.collections,
  queryFn: (): Promise<CollectionDto[]> =>
    fetchList('/users/me/collections', collectionDtoSchema, LIST_QUERY),
});

export const generationOptionsQueryOptions = queryOptions({
  queryKey: queryKeys.generationOptions,
  queryFn: async (): Promise<GenerationOptions> =>
    toGenerationOptions(
      generationOptionsDtoSchema.parse(await apiGet('/generations/options')),
    ),
  staleTime: 5 * 60_000,
});

export const generationsQueryOptions = queryOptions({
  queryKey: queryKeys.generations,
  queryFn: (): Promise<GenerationDto[]> =>
    fetchList('/users/me/generations', generationDtoSchema, LIST_QUERY),
  refetchInterval: (query) =>
    query.state.data?.some((generation) =>
      ['pending', 'queued', 'processing'].includes(generation.status),
    )
      ? 2500
      : false,
});

export const channelsQueryOptions = queryOptions({
  queryKey: queryKeys.channels,
  queryFn: (): Promise<LiveChannelDto[]> =>
    fetchList('/users/me/live-channels', liveChannelDtoSchema, LIST_QUERY),
});

export const overlaysQueryOptions = queryOptions({
  queryKey: queryKeys.overlays,
  queryFn: (): Promise<OverlayDto[]> =>
    fetchList('/users/me/overlays', overlayDtoSchema, LIST_QUERY),
});

export const triggersQueryOptions = queryOptions({
  queryKey: queryKeys.triggers,
  queryFn: (): Promise<LiveTriggerDto[]> =>
    fetchList('/users/me/live-triggers', liveTriggerDtoSchema, LIST_QUERY),
});

export const liveEventsQueryOptions = queryOptions({
  queryKey: queryKeys.liveEvents,
  queryFn: (): Promise<LiveEventDto[]> =>
    fetchList('/users/me/live-events', liveEventDtoSchema, LIST_QUERY),
});

export const liveExtensionsQueryOptions = queryOptions({
  queryKey: queryKeys.liveExtensions,
  queryFn: (): Promise<LiveExtensionConnectionDto[]> =>
    fetchList(
      '/users/me/live-extensions',
      liveExtensionConnectionDtoSchema,
      LIST_QUERY,
    ),
  refetchInterval: 15_000,
});

export function publicOverlayQueryOptions(token: string) {
  return queryOptions({
    queryKey: queryKeys.publicOverlay(token),
    queryFn: async (): Promise<PublicOverlayDto> =>
      publicOverlayDtoSchema.parse(
        await apiGet(`/public/overlays/${encodeURIComponent(token)}`),
      ),
    retry: false,
    staleTime: 10_000,
    refetchInterval: 30_000,
  });
}

export function usePublicOverlay(token: string) {
  return useQuery(publicOverlayQueryOptions(token));
}

export const dashboardBootstrapOptions = [
  meQueryOptions,
  walletQueryOptions,
  transactionsQueryOptions,
  paymentsQueryOptions,
  charactersQueryOptions,
  animationsQueryOptions,
  collectionsQueryOptions,
  generationsQueryOptions,
  generationOptionsQueryOptions,
  channelsQueryOptions,
  overlaysQueryOptions,
  triggersQueryOptions,
  liveEventsQueryOptions,
] as const;
