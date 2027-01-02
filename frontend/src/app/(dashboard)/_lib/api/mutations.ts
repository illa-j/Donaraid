import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiDelete, apiPatch, apiPost, apiPostForm } from '@/shared/api/client';
import { createDefaultOverlaySettings } from '@/app/overlay/_lib/scene-config';
import {
  initializeOverlaySettings,
  removeOverlaySettings,
} from '../overlay-settings-store';
import type {
  Collection,
  GenerationInput,
  LiveEventIngestInput,
  LivePlatform,
  LiveTriggerInput,
} from '../types';
import {
  animationGenerationRequestSchema,
  collectionDtoSchema,
  generationDtoSchema,
  overlayDtoSchema,
  starsInvoiceDtoSchema,
  userDtoSchema,
  liveEventIngestRequestSchema,
  liveEventIngestResponseDtoSchema,
  liveExtensionPairingCodeDtoSchema,
  type CollectionDto,
  type GenerationDto,
} from './schemas';
import { validateGenerationImage } from './uploads';
import { queryKeys } from './queries';

function normalizeOptionalText(value: unknown): unknown {
  if (typeof value !== 'string') return value;
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}

function cleanOptionalFields(
  payload: Record<string, unknown>,
  keys: readonly string[],
): Record<string, unknown> {
  const next: Record<string, unknown> = { ...payload };
  for (const key of keys) {
    if (key in next) next[key] = normalizeOptionalText(next[key]);
  }
  return next;
}

export function useUpdateProfileMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (patch: {
      first_name: string;
      last_name?: string | null;
      username?: string | null;
      language_code?: string | null;
    }) => {
      const body = cleanOptionalFields(
        { ...patch, first_name: patch.first_name.trim() },
        ['last_name', 'username', 'language_code'],
      );
      return userDtoSchema.parse(await apiPatch('/users/me', body));
    },
    onSuccess: (dto) => {
      queryClient.setQueryData(queryKeys.me, dto);
    },
  });
}

export function useUnlinkProviderMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (provider: 'telegram' | 'google') =>
      userDtoSchema.parse(await apiDelete(`/users/me/link/${provider}`)),
    onSuccess: (dto) => {
      queryClient.setQueryData(queryKeys.me, dto);
    },
  });
}

export function useLogoutMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await apiPost('/users/auth/logout');
    },
    onSettled: () => {
      queryClient.clear();
    },
  });
}

export function useCreateStarsInvoiceMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (credits: number) =>
      starsInvoiceDtoSchema.parse(
        await apiPost('/users/me/payments/stars', { credits }),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.payments });
      void queryClient.invalidateQueries({ queryKey: queryKeys.wallet });
      void queryClient.invalidateQueries({ queryKey: queryKeys.transactions });
    },
  });
}

function invalidateGenerationQueries(
  queryClient: ReturnType<typeof useQueryClient>,
) {
  void queryClient.invalidateQueries({ queryKey: queryKeys.generations });
  void queryClient.invalidateQueries({ queryKey: queryKeys.wallet });
  void queryClient.invalidateQueries({ queryKey: queryKeys.transactions });
}

export function useCreateGenerationMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: GenerationInput): Promise<GenerationDto> => {
      if (input.type === 'character') {
        validateGenerationImage(input.image);
        const prompt = input.prompt.trim();
        if (!prompt) throw new Error('Write a short prompt first.');
        const form = new FormData();
        form.append('image', input.image);
        form.append('provider', input.provider);
        form.append('prompt', prompt);
        return generationDtoSchema.parse(
          await apiPostForm('/users/me/generations/character', form, {
            headers: { 'Idempotency-Key': input.idempotency_key },
          }),
        );
      }
      const body = animationGenerationRequestSchema.parse({
        ...input,
        prompt: input.prompt.trim(),
        clip_name: input.clip_name.trim(),
      });
      return generationDtoSchema.parse(
        await apiPost('/users/me/generations', body),
      );
    },
    onSuccess: () => invalidateGenerationQueries(queryClient),
  });
}

export function useRetryGenerationMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string): Promise<GenerationDto> =>
      generationDtoSchema.parse(
        await apiPost(`/users/me/generations/${encodeURIComponent(id)}/retry`),
      ),
    onSuccess: () => invalidateGenerationQueries(queryClient),
  });
}

export function useUpdateCharacterMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: {
        name?: string;
        description?: string | null;
        is_public?: boolean;
      };
    }) => {
      const body = cleanOptionalFields({ ...patch }, ['description']);
      return apiPatch(`/users/me/characters/${id}`, body);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.characters });
    },
  });
}

export function useDeleteCharacterMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      const overlays = queryClient.getQueryData<
        { id: string; character_id: string }[]
      >(queryKeys.overlays);
      await apiDelete(`/users/me/characters/${id}`);
      return {
        id,
        removedOverlayIds: (overlays ?? [])
          .filter((o) => o.character_id === id)
          .map((o) => o.id),
      };
    },
    onSuccess: ({ removedOverlayIds }) => {
      for (const overlayId of removedOverlayIds) {
        removeOverlaySettings(overlayId);
      }
      void queryClient.invalidateQueries({ queryKey: queryKeys.dashboard });
    },
  });
}

export function useDeleteAnimationMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/users/me/animations/${id}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.animations });
      void queryClient.invalidateQueries({ queryKey: queryKeys.triggers });
      void queryClient.invalidateQueries({ queryKey: queryKeys.generations });
    },
  });
}

export function useCreateCollectionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: {
      name: string;
      description?: string | null;
      is_public?: boolean;
    }) => {
      const body = cleanOptionalFields(
        {
          name: input.name.trim(),
          description: input.description ?? null,
          is_public: input.is_public ?? false,
        },
        ['description'],
      );
      return collectionDtoSchema.parse(
        await apiPost('/users/me/collections', body),
      );
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.collections });
    },
  });
}

export function useUpdateCollectionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: {
        name?: string;
        description?: string | null;
        is_public?: boolean;
        character_ids?: string[];
      };
    }) => {
      const normalized = {
        ...patch,
        ...(patch.name !== undefined ? { name: patch.name.trim() } : {}),
      };
      const body = cleanOptionalFields(normalized, ['description']);
      return collectionDtoSchema.parse(
        await apiPatch(`/users/me/collections/${id}`, body),
      );
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.collections });
    },
  });
}

export function useDeleteCollectionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/users/me/collections/${id}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.collections });
    },
  });
}

export function useToggleCollectionCharacterMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: {
      collectionId: string;
      characterId: string;
      attach: boolean;
    }): Promise<Collection> => {
      const path = `/users/me/collections/${input.collectionId}/characters/${input.characterId}`;
      const dto = collectionDtoSchema.parse(
        input.attach ? await apiPost(path) : await apiDelete(path),
      );
      return {
        id: dto.id,
        user_id: dto.user_id,
        name: dto.name,
        description: dto.description ?? null,
        is_public: dto.is_public,
        character_ids: dto.character_ids ?? [],
        created_at: dto.created_at ?? '',
        updated_at: dto.updated_at ?? dto.created_at ?? '',
      };
    },
    onMutate: ({ collectionId, characterId, attach }) => {
      const previous = queryClient.getQueryData<CollectionDto[]>(
        queryKeys.collections,
      );
      queryClient.setQueryData<CollectionDto[]>(queryKeys.collections, (rows) =>
        rows?.map((collection) =>
          collection.id === collectionId
            ? {
                ...collection,
                character_ids: attach
                  ? Array.from(
                      new Set([...collection.character_ids, characterId]),
                    )
                  : collection.character_ids.filter((id) => id !== characterId),
              }
            : collection,
        ),
      );
      void queryClient.cancelQueries({ queryKey: queryKeys.collections });
      return { previous };
    },
    onError: (_error, _input, context) => {
      if (context?.previous) {
        queryClient.setQueryData(queryKeys.collections, context.previous);
      }
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.collections });
    },
  });
}

export function useCreateChannelMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: {
      platform: LivePlatform;
      external_channel_id: string;
      handle?: string | null;
      display_name?: string | null;
      avatar_url?: string | null;
      is_active?: boolean;
    }) => {
      const body = cleanOptionalFields(
        {
          platform: input.platform,
          external_channel_id: input.external_channel_id.trim(),
          handle: input.handle ?? null,
          display_name: input.display_name ?? null,
          avatar_url: input.avatar_url ?? null,
          is_active: input.is_active ?? true,
        },
        ['handle', 'display_name', 'avatar_url'],
      );
      return apiPost('/users/me/live-channels', body);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.channels });
    },
  });
}

export function useUpdateChannelMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: {
        platform?: LivePlatform;
        external_channel_id?: string;
        handle?: string | null;
        display_name?: string | null;
        avatar_url?: string | null;
        is_active?: boolean;
      };
    }) => {
      const body = cleanOptionalFields({ ...patch }, [
        'handle',
        'display_name',
        'avatar_url',
      ]);
      return apiPatch(`/users/me/live-channels/${id}`, body);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.channels });
    },
  });
}

export function useDeleteChannelMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/users/me/live-channels/${id}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.channels });
      void queryClient.invalidateQueries({ queryKey: queryKeys.liveEvents });
    },
  });
}

export function useCreateOverlayMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: { character_id: string; channel_id: string }) =>
      overlayDtoSchema.parse(
        await apiPost('/users/me/overlays', {
          character_id: input.character_id,
          channel_id: input.channel_id,
          is_active: true,
        }),
      ),
    onSuccess: (dto) => {
      initializeOverlaySettings(dto.id, createDefaultOverlaySettings());
      void queryClient.invalidateQueries({ queryKey: queryKeys.overlays });
    },
  });
}

export function useUpdateOverlayMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: { is_active?: boolean; channel_id?: string };
    }) =>
      overlayDtoSchema.parse(await apiPatch(`/users/me/overlays/${id}`, patch)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.overlays });
    },
  });
}

export function useRotateOverlayTokenMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      overlayDtoSchema.parse(
        await apiPost(`/users/me/overlays/${id}/rotate-token`),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.overlays });
    },
  });
}

export function useRotateIngestTokenMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) =>
      overlayDtoSchema.parse(
        await apiPost(`/users/me/overlays/${id}/rotate-ingest-token`),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.overlays });
    },
  });
}

export function useSendTestEventMutation(overlayId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: LiveEventIngestInput) =>
      liveEventIngestResponseDtoSchema.parse(
        await apiPost(
          `/users/me/overlays/${encodeURIComponent(overlayId)}/test-event`,
          liveEventIngestRequestSchema.parse(input),
        ),
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.liveEvents });
    },
  });
}

export function useCreateLiveExtensionPairingCodeMutation() {
  return useMutation({
    mutationFn: async (overlayId: string) =>
      liveExtensionPairingCodeDtoSchema.parse(
        await apiPost('/users/me/live-extensions/pairing-codes', {
          overlay_id: overlayId,
        }),
      ),
  });
}

export function useRevokeLiveExtensionConnectionMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (connectionId: string) => {
      await apiDelete(
        `/users/me/live-extensions/${encodeURIComponent(connectionId)}`,
      );
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: queryKeys.liveExtensions,
      });
    },
  });
}

export function useDeleteOverlayMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/users/me/overlays/${id}`);
      return id;
    },
    onSuccess: (id) => {
      removeOverlaySettings(id);
      void queryClient.invalidateQueries({ queryKey: queryKeys.overlays });
      void queryClient.invalidateQueries({ queryKey: queryKeys.liveEvents });
    },
  });
}

function triggerPayload(input: Partial<LiveTriggerInput>) {
  return cleanOptionalFields(
    {
      ...input,
      ...(input.event_key !== undefined
        ? { event_key: input.event_key.trim() }
        : {}),
      ...(input.event_name !== undefined
        ? { event_name: input.event_name.trim() }
        : {}),
    },
    ['line'],
  );
}

export function useCreateTriggerMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: LiveTriggerInput) =>
      apiPost('/users/me/live-triggers', triggerPayload(input)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.triggers });
    },
  });
}

export function useUpdateTriggerMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      patch,
    }: {
      id: string;
      patch: Partial<LiveTriggerInput>;
    }) => apiPatch(`/users/me/live-triggers/${id}`, triggerPayload(patch)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.triggers });
    },
  });
}

export function useDeleteTriggerMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await apiDelete(`/users/me/live-triggers/${id}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.triggers });
      void queryClient.invalidateQueries({ queryKey: queryKeys.liveEvents });
    },
  });
}
