import { getOverlaySettings } from '../overlay-settings-store';
import type {
  Animation,
  Character,
  Collection,
  DashboardUser,
  Generation,
  GenerationStatus,
  LiveChannel,
  LiveEvent,
  LiveTrigger,
  Overlay,
  Payment,
  StreamSession,
  Transaction,
  Wallet,
} from '../types';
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
    seed: dto.seed ?? null,
    error: dto.error ?? null,
    completed_at: dto.completed_at ?? null,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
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
    token: dto.token,
    is_active: dto.is_active,
    settings: getOverlaySettings(dto.id, dto.token),
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}

export function toStreamSession(dto: StreamSessionDto): StreamSession {
  return {
    id: dto.id,
    user_id: dto.user_id,
    channel_id: dto.channel_id,
    overlay_id: dto.overlay_id,
    character_id: dto.character_id,
    platform: dto.platform,
    external_stream_id: dto.external_stream_id ?? null,
    title: dto.title ?? null,
    status: dto.status,
    started_at: dto.started_at ?? null,
    ended_at: dto.ended_at ?? null,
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
    cooldown_seconds: dto.cooldown_seconds,
    priority: dto.priority,
    is_enabled: dto.is_enabled,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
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
    session_id: dto.session_id,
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
    trigger_id: dto.trigger_id ?? null,
    status: dto.status,
    occurred_at: dto.occurred_at,
    processed_at: dto.processed_at ?? null,
    created_at: dateOrEmpty(dto.created_at),
    updated_at: dateOrEmpty(dto.updated_at ?? dto.created_at),
  };
}
