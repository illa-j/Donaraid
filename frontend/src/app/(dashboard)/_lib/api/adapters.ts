import { getOverlaySettings } from '../overlay-settings-store';
import type {
  Animation,
  Character,
  Collection,
  DashboardUser,
  Generation,
  GenerationOptions,
  GenerationResultData,
  GenerationStatus,
  LiveChannel,
  LiveEvent,
  LiveExtensionConnection,
  LiveTrigger,
  Overlay,
  Payment,
  Transaction,
  Wallet,
} from '../types';
import type {
  AnimationDto,
  CharacterDto,
  CollectionDto,
  GenerationDto,
  GenerationOptionsDto,
  LiveChannelDto,
  LiveEventDto,
  LiveExtensionConnectionDto,
  LiveTriggerDto,
  OverlayDto,
  PaymentDto,
  TransactionDto,
  UserDto,
  WalletDto,
} from './schemas';

function dateOrEmpty(value: string | null | undefined): string {
  return value ?? '';
}

export function toUser(dto: UserDto): DashboardUser {
  return {
    id: dto.id,
    first_name: dto.first_name,
    last_name: dto.last_name ?? null,
    username: dto.username ?? null,
    language_code: dto.language_code ?? null,
    photo_url: dto.photo_url ?? null,
    telegram_linked: dto.telegram_id != null,
    google_linked: dto.google_sub != null,
    google_email: dto.google_email ?? null,
    created_at: dateOrEmpty(dto.created_at),
  };
}

export function toWallet(dto: WalletDto): Wallet {
  return {
    id: dto.id,
    user_id: dto.user_id,
    balance: dto.balance,
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toCharacter(dto: CharacterDto): Character {
  return {
    id: dto.id,
    user_id: dto.user_id,
    name: dto.name,
    description: dto.description ?? null,
    model_url: dto.model_url,
    preview_url: dto.preview_url ?? null,
    rig_fbx_url: dto.rig_fbx_url ?? null,
    rigged_model_url: dto.rigged_model_url ?? null,
    is_rigged: dto.is_rigged ?? false,
    is_public: dto.is_public,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toAnimation(dto: AnimationDto): Animation {
  return {
    id: dto.id,
    character_id: dto.character_id,
    name: dto.name,
    description: dto.description ?? null,
    file_url: dto.file_url,
    duration_ms: dto.duration_ms ?? null,
    clip_name: dto.clip_name ?? null,
    is_loop: dto.is_loop ?? false,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toCollection(dto: CollectionDto): Collection {
  return {
    id: dto.id,
    user_id: dto.user_id,
    name: dto.name,
    description: dto.description ?? null,
    is_public: dto.is_public,
    character_ids: dto.character_ids ?? [],
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toGeneration(dto: GenerationDto): Generation {
  return {
    id: dto.id,
    user_id: dto.user_id,
    type: dto.type,
    status: dto.status as GenerationStatus,
    prompt: dto.prompt ?? '',
    input_image_url: dto.input_image_url ?? null,
    character_id: dto.character_id ?? null,
    animation_id: dto.animation_id ?? null,
    credits_spent: dto.credits_spent,
    runpod_job_id: dto.runpod_job_id ?? null,
    runpod_endpoint_id: dto.runpod_endpoint_id ?? null,
    provider: dto.provider ?? null,
    stage: dto.stage ?? null,
    progress: dto.progress ?? null,
    duration_seconds: dto.duration_seconds ?? null,
    duration_ms: dto.duration_ms ?? null,
    clip_name: dto.clip_name ?? null,
    is_loop: dto.is_loop ?? null,
    result: (dto.result as GenerationResultData | null | undefined) ?? null,
    seed: dto.seed ?? null,
    error: dto.error ?? null,
    completed_at: dto.completed_at ?? null,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toGenerationOptions(
  dto: GenerationOptionsDto,
): GenerationOptions {
  return {
    character_providers: dto.character_providers.map((provider) => ({
      id: provider.id,
      label: provider.label,
      description: provider.description ?? null,
      cost_credits: provider.cost_credits,
    })),
    animation_cost_credits: dto.animation_cost_credits,
    animation_duration_seconds: { ...dto.animation_duration_seconds },
    max_prompt_length: dto.max_prompt_length,
    max_clip_name_length: dto.max_clip_name_length,
  };
}

export function toTransaction(dto: TransactionDto): Transaction {
  return {
    id: dto.id,
    wallet_id: dto.wallet_id,
    type: dto.type,
    amount: dto.amount,
    balance_after: dto.balance_after,
    description: dto.description ?? null,
    payment_id: dto.payment_id ?? null,
    created_at: dateOrEmpty(dto.created_at),
  };
}

export function toPayment(dto: PaymentDto): Payment {
  return {
    id: dto.id,
    user_id: dto.user_id,
    credits: dto.credits,
    stars_amount: dto.stars_amount,
    payload: dto.payload,
    status: dto.status,
    payment_link: dto.payment_link ?? null,
    completed_at: dto.completed_at ?? null,
    created_at: dateOrEmpty(dto.created_at),
  };
}

export function toLiveChannel(dto: LiveChannelDto): LiveChannel {
  return {
    id: dto.id,
    user_id: dto.user_id,
    platform: dto.platform,
    external_channel_id: dto.external_channel_id,
    handle: dto.handle ?? null,
    display_name: dto.display_name ?? null,
    avatar_url: dto.avatar_url ?? null,
    is_active: dto.is_active,
    connected_at: dateOrEmpty(dto.connected_at ?? dto.created_at),
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toOverlay(dto: OverlayDto): Overlay {
  return {
    id: dto.id,
    user_id: dto.user_id,
    character_id: dto.character_id,
    channel_id: dto.channel_id,
    token: dto.token,
    ingest_token: dto.ingest_token ?? null,
    is_active: dto.is_active,
    settings: getOverlaySettings(dto.id, dto.token),
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toLiveTrigger(dto: LiveTriggerDto): LiveTrigger {
  return {
    id: dto.id,
    user_id: dto.user_id,
    character_id: dto.character_id,
    platform: dto.platform,
    event_type: dto.event_type,
    event_key: dto.event_key,
    event_name: dto.event_name,
    animation_id: dto.animation_id ?? null,
    line: dto.line ?? null,
    queue_ttl_seconds: dto.queue_ttl_seconds,
    priority: dto.priority,
    is_enabled: dto.is_enabled,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toLiveExtensionConnection(
  dto: LiveExtensionConnectionDto,
): LiveExtensionConnection {
  return {
    id: dto.id,
    overlay_id: dto.overlay_id,
    name: dto.name ?? null,
    is_active: dto.is_active,
    created_at: dateOrEmpty(dto.created_at),
    last_used_at: dto.last_used_at ?? null,
    revoked_at: dto.revoked_at ?? null,
  };
}

function parseAmount(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null;
  const parsed = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function toLiveEvent(dto: LiveEventDto): LiveEvent {
  return {
    id: dto.id,
    overlay_id: dto.overlay_id,
    platform: dto.platform,
    event_type: dto.event_type,
    external_event_id: dto.external_event_id ?? null,
    actor_external_id: dto.actor_external_id ?? null,
    actor_username: dto.actor_username ?? null,
    actor_display_name: dto.actor_display_name ?? null,
    event_key: dto.event_key,
    event_name: dto.event_name,
    quantity: dto.quantity ?? null,
    coin_value: dto.coin_value ?? null,
    amount: parseAmount(dto.amount),
    currency: dto.currency ?? null,
    status: dto.status,
    occurred_at: dto.occurred_at,
    processed_at: dto.processed_at ?? null,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}
