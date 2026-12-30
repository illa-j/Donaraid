import { z } from 'zod';

const nullableTimestamp = z.string().nullable().optional();
const decimalish = z.union([z.number(), z.string()]).nullable().optional();

const generationTypeSchema = z.enum(['character', 'animation']);
const generationStatusSchema = z.enum([
  'pending',
  'queued',
  'processing',
  'completed',
  'failed',
  'cancelled',
  'timed_out',
]);
const transactionTypeSchema = z.enum([
  'top_up',
  'spend',
  'refund',
  'bonus',
  'adjustment',
]);
const paymentStatusSchema = z.enum([
  'pending',
  'completed',
  'failed',
  'refunded',
  'cancelled',
]);
const livePlatformSchema = z.enum(['tiktok_live', 'youtube']);
const liveEventTypeSchema = z.enum([
  'gift',
  'subscription',
  'paid_subscription',
]);
const liveEventStatusSchema = z.enum([
  'received',
  'queued',
  'played',
  'ignored',
  'failed',
]);
const streamStatusSchema = z.enum(['scheduled', 'live', 'ended', 'failed']);

export const userDtoSchema = z.object({
  id: z.string(),
  telegram_id: z.number().nullable().optional(),
  google_sub: z.string().nullable().optional(),
  google_email: z.string().nullable().optional(),
  username: z.string().nullable().optional(),
  first_name: z.string(),
  last_name: z.string().nullable().optional(),
  language_code: z.string().nullable().optional(),
  photo_url: z.string().nullable().optional(),
  is_blocked: z.boolean(),
  last_active_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type UserDto = z.infer<typeof userDtoSchema>;

export const walletDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  balance: z.number(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type WalletDto = z.infer<typeof walletDtoSchema>;

export const characterDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  name: z.string(),
  description: z.string().nullable().optional(),
  model_url: z.string(),
  preview_url: z.string().nullable().optional(),
  is_public: z.boolean(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type CharacterDto = z.infer<typeof characterDtoSchema>;

export const animationDtoSchema = z.object({
  id: z.string(),
  character_id: z.string(),
  name: z.string(),
  description: z.string().nullable().optional(),
  file_url: z.string(),
  duration_ms: z.number().nullable().optional(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type AnimationDto = z.infer<typeof animationDtoSchema>;

export const collectionDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  name: z.string(),
  description: z.string().nullable().optional(),
  is_public: z.boolean(),
  character_ids: z.array(z.string()).default([]),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type CollectionDto = z.infer<typeof collectionDtoSchema>;

export const generationDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  type: generationTypeSchema,
  status: generationStatusSchema,
  prompt: z.string().nullable().optional(),
  input_image_url: z.string().nullable().optional(),
  character_id: z.string().nullable().optional(),
  animation_id: z.string().nullable().optional(),
  credits_spent: z.number(),
  runpod_job_id: z.string().nullable().optional(),
  runpod_endpoint_id: z.string().nullable().optional(),
  seed: z.number().nullable().optional(),
  error: z.string().nullable().optional(),
  completed_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type GenerationDto = z.infer<typeof generationDtoSchema>;

export const transactionDtoSchema = z.object({
  id: z.string(),
  wallet_id: z.string(),
  type: transactionTypeSchema,
  amount: z.number(),
  balance_after: z.number(),
  description: z.string().nullable().optional(),
  payment_id: z.string().nullable().optional(),
  generation_id: z.string().nullable().optional(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type TransactionDto = z.infer<typeof transactionDtoSchema>;

export const paymentDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  credits: z.number(),
  stars_amount: z.number(),
  payload: z.string(),
  status: paymentStatusSchema,
  payment_link: z.string().nullable().optional(),
  completed_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type PaymentDto = z.infer<typeof paymentDtoSchema>;

export const starsInvoiceDtoSchema = z.object({
  payment_id: z.string(),
  invoice_link: z.string(),
  stars: z.number(),
  credits: z.number(),
});
export type StarsInvoiceDto = z.infer<typeof starsInvoiceDtoSchema>;

export const liveChannelDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  platform: livePlatformSchema,
  external_channel_id: z.string(),
  handle: z.string().nullable().optional(),
  display_name: z.string().nullable().optional(),
  avatar_url: z.string().nullable().optional(),
  is_active: z.boolean(),
  connected_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type LiveChannelDto = z.infer<typeof liveChannelDtoSchema>;

export const overlayDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  character_id: z.string(),
  token: z.string(),
  is_active: z.boolean(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type OverlayDto = z.infer<typeof overlayDtoSchema>;

export const streamSessionDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  channel_id: z.string(),
  overlay_id: z.string(),
  character_id: z.string(),
  platform: livePlatformSchema,
  external_stream_id: z.string().nullable().optional(),
  title: z.string().nullable().optional(),
  status: streamStatusSchema,
  started_at: nullableTimestamp,
  ended_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type StreamSessionDto = z.infer<typeof streamSessionDtoSchema>;

export const liveTriggerDtoSchema = z.object({
  id: z.string(),
  user_id: z.string(),
  character_id: z.string(),
  platform: livePlatformSchema,
  event_type: liveEventTypeSchema,
  event_key: z.string(),
  event_name: z.string(),
  animation_id: z.string().nullable().optional(),
  line: z.string().nullable().optional(),
  cooldown_seconds: z.number(),
  priority: z.number(),
  is_enabled: z.boolean(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type LiveTriggerDto = z.infer<typeof liveTriggerDtoSchema>;

export const liveEventDtoSchema = z.object({
  id: z.string(),
  session_id: z.string(),
  platform: livePlatformSchema,
  event_type: liveEventTypeSchema,
  external_event_id: z.string().nullable().optional(),
  event_key: z.string(),
  event_name: z.string(),
  actor_external_id: z.string().nullable().optional(),
  actor_username: z.string().nullable().optional(),
  actor_display_name: z.string().nullable().optional(),
  quantity: z.number().nullable().optional(),
  coin_value: z.number().nullable().optional(),
  amount: decimalish,
  currency: z.string().nullable().optional(),
  trigger_id: z.string().nullable().optional(),
  status: liveEventStatusSchema,
  occurred_at: z.string(),
  processed_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type LiveEventDto = z.infer<typeof liveEventDtoSchema>;

export const publicOverlayDtoSchema = z.object({
  id: z.string(),
  character_id: z.string(),
  is_active: z.boolean(),
  character: characterDtoSchema,
  animations: z.array(animationDtoSchema),
});
export type PublicOverlayDto = z.infer<typeof publicOverlayDtoSchema>;

export const listSchema = <T extends z.ZodType>(item: T) => z.array(item);
