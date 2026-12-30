import type { OverlaySettings } from '../../overlay/_lib/scene-config';

export type GenerationType = 'character' | 'animation';

export type GenerationStatus =
  | 'pending'
  | 'queued'
  | 'processing'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'timed_out';

export type TransactionType =
  'top_up' | 'spend' | 'refund' | 'bonus' | 'adjustment';

export type PaymentStatus =
  'pending' | 'completed' | 'failed' | 'refunded' | 'cancelled';

export interface DashboardUser {
  id: string;
  first_name: string;
  last_name: string | null;
  username: string | null;
  language_code: string | null;
  photo_url: string | null;
  telegram_linked: boolean;
  google_linked: boolean;
  google_email: string | null;
  created_at: string;
}

export interface Wallet {
  id: string;
  user_id: string;
  balance: number;
  updated_at: string;
}

export interface Character {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  model_url: string;
  preview_url: string | null;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface Animation {
  id: string;
  character_id: string;
  name: string;
  description: string | null;
  file_url: string;
  duration_ms: number | null;
  created_at: string;
  updated_at: string;
}

export interface Collection {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  is_public: boolean;
  character_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface Generation {
  id: string;
  user_id: string;
  type: GenerationType;
  status: GenerationStatus;
  prompt: string;
  input_image_url: string | null;
  character_id: string | null;
  animation_id: string | null;
  credits_spent: number;
  runpod_job_id: string | null;
  seed: number | null;
  error: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Transaction {
  id: string;
  wallet_id: string;
  type: TransactionType;
  amount: number;
  balance_after: number;
  description: string | null;
  payment_id: string | null;
  created_at: string;
}

export interface Payment {
  id: string;
  user_id: string;
  credits: number;
  stars_amount: number;
  payload: string;
  status: PaymentStatus;
  payment_link: string | null;
  completed_at: string | null;
  created_at: string;
}

export type LivePlatform = 'tiktok_live' | 'youtube';

export type LiveEventType = 'gift' | 'subscription' | 'paid_subscription';

export type StreamStatus = 'scheduled' | 'live' | 'ended' | 'failed';

export type LiveEventStatus =
  'received' | 'queued' | 'played' | 'ignored' | 'failed';

export interface LiveChannel {
  id: string;
  user_id: string;
  platform: LivePlatform;
  external_channel_id: string;
  handle: string | null;
  display_name: string | null;
  avatar_url: string | null;
  is_active: boolean;
  connected_at: string;
  created_at: string;
  updated_at: string;
}

export interface Overlay {
  id: string;
  user_id: string;
  character_id: string;
  token: string;
  is_active: boolean;
  /** Local-only scene configuration (browser storage, no backend coupling). */
  settings: OverlaySettings;
  created_at: string;
  updated_at: string;
}

export interface StreamSession {
  id: string;
  user_id: string;
  channel_id: string;
  overlay_id: string;
  character_id: string;
  platform: LivePlatform;
  external_stream_id: string | null;
  title: string | null;
  status: StreamStatus;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LiveTrigger {
  id: string;
  user_id: string;
  character_id: string;
  platform: LivePlatform;
  event_type: LiveEventType;
  event_key: string;
  event_name: string;
  animation_id: string | null;
  line: string | null;
  cooldown_seconds: number;
  priority: number;
  is_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface LiveEvent {
  id: string;
  session_id: string;
  platform: LivePlatform;
  event_type: LiveEventType;
  external_event_id: string | null;
  actor_external_id: string | null;
  actor_username: string | null;
  actor_display_name: string | null;
  event_key: string;
  event_name: string;
  quantity: number | null;
  coin_value: number | null;
  amount: number | null;
  currency: string | null;
  trigger_id: string | null;
  status: LiveEventStatus;
  occurred_at: string;
  processed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LiveIncomingEventInput {
  session_id?: string;
  platform: LivePlatform;
  event_type: LiveEventType;
  event_key: string;
  event_name?: string;
  external_event_id?: string | null;
  actor_external_id?: string | null;
  actor_username?: string | null;
  actor_display_name?: string | null;
  quantity?: number | null;
  coin_value?: number | null;
  amount?: number | null;
  currency?: string | null;
}

export interface LiveTriggerInput {
  character_id: string;
  platform: LivePlatform;
  event_type: LiveEventType;
  event_key: string;
  event_name: string;
  animation_id?: string | null;
  line?: string | null;
  cooldown_seconds: number;
  priority: number;
  is_enabled: boolean;
}

export interface DashboardState {
  version: 1;
  user: DashboardUser;
  wallet: Wallet;
  characters: Character[];
  animations: Animation[];
  collections: Collection[];
  generations: Generation[];
  transactions: Transaction[];
  payments: Payment[];
  live_channels: LiveChannel[];
  overlays: Overlay[];
  stream_sessions: StreamSession[];
  live_triggers: LiveTrigger[];
  live_events: LiveEvent[];
}

export interface LiveEventResult {
  ok: boolean;
  error?: string;
  state?: DashboardState;
  event?: LiveEvent;
  matched?: boolean;
  duplicate?: boolean;
}

export interface GenerationInput {
  type: GenerationType;
  prompt: string;
  input_image_url?: string | null;
  character_id?: string | null;
  seed?: number | null;
}

export interface GenerationResult {
  ok: boolean;
  error?: string;
  state?: DashboardState;
  generation?: Generation;
}

export interface SimpleResult {
  ok: boolean;
  error?: string;
  state?: DashboardState;
}
