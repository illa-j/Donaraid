import type { OverlaySettings } from '../../overlay/_lib/scene-config';

export type GenerationType = 'character' | 'animation';

export type GenerationProvider = 'hunyuan' | 'hymotion';
export type CharacterProviderId = 'hunyuan';

export interface GenerationProviderOption {
  id: CharacterProviderId;
  label: string;
  description: string | null;
  cost_credits: number;
}

export interface GenerationDurationLimits {
  min: number;
  max: number;
  default: number;
}

export interface GenerationOptions {
  character_providers: GenerationProviderOption[];
  animation_cost_credits: number;
  animation_duration_seconds: GenerationDurationLimits;
  max_prompt_length: number;
  max_clip_name_length: number;
}

export interface GenerationRigResult {
  ok: boolean;
  seed: number | null;
  error: string | null;
}

export interface GenerationResultData {
  readonly rig?: GenerationRigResult | null;
  readonly [key: string]: unknown;
}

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
  rig_fbx_url: string | null;
  rigged_model_url: string | null;
  is_rigged: boolean;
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
  clip_name: string | null;
  is_loop: boolean;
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
  runpod_endpoint_id: string | null;
  provider: GenerationProvider | null;
  stage: string | null;
  progress: number | null;
  duration_seconds: number | null;
  duration_ms: number | null;
  clip_name: string | null;
  is_loop: boolean | null;
  result: GenerationResultData | null;
  seed: number | null;
  error: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export type CharacterGenerationJob = Pick<
  Generation,
  'id' | 'prompt' | 'status'
>;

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

export type LiveEventType = 'gift' | 'follow' | 'paid_follow';

export type LiveEventStatus = 'received' | 'queued' | 'ignored' | 'failed';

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

export interface LiveExtensionConnection {
  id: string;
  overlay_id: string;
  name: string | null;
  is_active: boolean;
  created_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
}

export interface LiveExtensionPairingCode {
  code: string;
  expires_at: string;
}

export interface Overlay {
  id: string;
  user_id: string;
  character_id: string;
  channel_id: string;
  token: string;
  /** Only returned by create/rotate responses; null on list/GET. */
  ingest_token: string | null;
  is_active: boolean;
  /** Local-only scene configuration (browser storage, no backend coupling). */
  settings: OverlaySettings;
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
  queue_ttl_seconds: number;
  priority: number;
  is_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface LiveEvent {
  id: string;
  overlay_id: string;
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
  status: LiveEventStatus;
  occurred_at: string;
  processed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LiveEventIngestInput {
  event_id?: string | null;
  type: LiveEventType;
  event_key: string;
  event_name?: string | null;
  occurred_at?: string | null;
  actor_external_id?: string | null;
  actor_username?: string | null;
  actor_display_name?: string | null;
  quantity?: number | null;
  coin_value?: number | null;
  amount?: number | null;
  currency?: string | null;
}

export interface LiveEventIngestResponse {
  event_id: string;
  status: LiveEventStatus;
  duplicate: boolean;
  actions_created: number;
}

export interface OverlayAction {
  action_id: string;
  animation_id: string | null;
  line: string | null;
  duration_ms: number | null;
  priority: number;
  expires_at: string | null;
}

export interface LiveTriggerInput {
  character_id: string;
  platform: LivePlatform;
  event_type: LiveEventType;
  event_key: string;
  event_name: string;
  animation_id?: string | null;
  line?: string | null;
  queue_ttl_seconds: number;
  priority: number;
  is_enabled: boolean;
}

export interface CharacterGenerationInput {
  type: 'character';
  provider: CharacterProviderId;
  prompt: string;
  image: File;
  idempotency_key: string;
}

export interface AnimationGenerationInput {
  type: 'animation';
  prompt: string;
  character_id: string;
  duration_seconds: number;
  clip_name: string;
  is_loop: boolean;
}

export type GenerationInput =
  CharacterGenerationInput | AnimationGenerationInput;
