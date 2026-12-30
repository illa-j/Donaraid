import { z } from 'zod';

const nullableTimestamp = z.string().nullable().optional();
const decimalish = z.union([z.number(), z.string()]).nullable().optional();

const generationTypeSchema = z.enum(['character', 'animation']);
const generationProviderSchema = z.enum(['hunyuan', 'hy3d36', 'hymotion']);
const characterProviderSchema = z.enum(['hunyuan', 'hy3d36']);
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
const liveEventTypeSchema = z.enum(['gift', 'follow', 'paid_follow']);
const liveEventStatusSchema = z.enum([
  'received',
  'queued',
  'ignored',
  'failed',
]);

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
  rig_fbx_url: z.string().nullable(),
  rigged_model_url: z.string().nullable(),
  is_rigged: z.boolean(),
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
  clip_name: z.string().nullable(),
  is_loop: z.boolean(),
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
  provider: generationProviderSchema.nullable(),
  stage: z.string().nullable(),
  progress: z.number().nullable(),
  duration_seconds: z.number().nullable(),
  duration_ms: z.number().nullable(),
  clip_name: z.string().nullable(),
  is_loop: z.boolean().nullable(),
  result: z.record(z.string(), z.unknown()).nullable(),
  seed: z.number().nullable().optional(),
  error: z.string().nullable().optional(),
  completed_at: nullableTimestamp,
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type GenerationDto = z.infer<typeof generationDtoSchema>;

export const generationProviderOptionDtoSchema = z.object({
  id: characterProviderSchema,
  label: z.string(),
  description: z.string().nullable().optional(),
  cost_credits: z.number(),
});
export type GenerationProviderOptionDto = z.infer<
  typeof generationProviderOptionDtoSchema
>;

export const generationDurationLimitsDtoSchema = z.object({
  min: z.number(),
  max: z.number(),
  default: z.number(),
});
export type GenerationDurationLimitsDto = z.infer<
  typeof generationDurationLimitsDtoSchema
>;

export const generationOptionsDtoSchema = z.object({
  character_providers: z.array(generationProviderOptionDtoSchema),
  animation_cost_credits: z.number(),
  animation_duration_seconds: generationDurationLimitsDtoSchema,
  max_prompt_length: z.number(),
  max_clip_name_length: z.number(),
});
export type GenerationOptionsDto = z.infer<typeof generationOptionsDtoSchema>;

export const uploadContentTypeSchema = z.enum([
  'image/png',
  'image/jpeg',
  'image/webp',
]);
export const uploadPresignRequestSchema = z.object({
  content_type: uploadContentTypeSchema,
  size_bytes: z
    .number()
    .int()
    .positive()
    .max(10 * 1024 * 1024),
});
export type UploadPresignRequestDto = z.infer<
  typeof uploadPresignRequestSchema
>;

export const uploadPresignResponseDtoSchema = z.object({
  upload_url: z.string(),
  method: z.string(),
  headers: z.record(z.string(), z.string()),
  key: z.string(),
  public_url: z.string(),
  expires_at: z.string(),
});
export type UploadPresignResponseDto = z.infer<
  typeof uploadPresignResponseDtoSchema
>;

const generationPromptSchema = z
  .string()
  .trim()
  .min(1, 'Write a short prompt first.')
  .max(1024, 'Prompt must be 1024 characters or fewer.');

export const characterGenerationRequestSchema = z.object({
  type: z.literal('character'),
  provider: characterProviderSchema,
  prompt: generationPromptSchema,
  input_image_url: z.string().trim().min(1).max(2048),
});

export const animationGenerationRequestSchema = z.object({
  type: z.literal('animation'),
  prompt: generationPromptSchema,
  character_id: z.string().min(1),
  duration_seconds: z.number().int().min(1).max(60),
  clip_name: z
    .string()
    .trim()
    .min(1)
    .max(100)
    .regex(/^[a-z0-9][a-z0-9_-]*$/),
  is_loop: z.boolean(),
});

export const generationCreateRequestSchema = z.discriminatedUnion('type', [
  characterGenerationRequestSchema,
  animationGenerationRequestSchema,
]);
export type GenerationCreateRequest = z.infer<
  typeof generationCreateRequestSchema
>;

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
  channel_id: z.string(),
  token: z.string(),
  ingest_token: z.string().nullable().optional(),
  is_active: z.boolean(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type OverlayDto = z.infer<typeof overlayDtoSchema>;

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
  queue_ttl_seconds: z.number(),
  priority: z.number(),
  is_enabled: z.boolean(),
  created_at: nullableTimestamp,
  updated_at: nullableTimestamp,
});
export type LiveTriggerDto = z.infer<typeof liveTriggerDtoSchema>;

export const liveEventDtoSchema = z.object({
  id: z.string(),
  overlay_id: z.string(),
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
  channel_id: z.string(),
  is_active: z.boolean(),
  character: characterDtoSchema,
  animations: z.array(animationDtoSchema),
});
export type PublicOverlayDto = z.infer<typeof publicOverlayDtoSchema>;

export const liveEventIngestRequestSchema = z
  .object({
    event_id: z.string().max(255).nullable().optional(),
    type: liveEventTypeSchema,
    event_key: z.string().min(1).max(100),
    event_name: z.string().max(100).nullable().optional(),
    occurred_at: z.string().nullable().optional(),
    actor_external_id: z.string().max(255).nullable().optional(),
    actor_username: z.string().max(255).nullable().optional(),
    actor_display_name: z.string().max(255).nullable().optional(),
    quantity: z.number().int().positive().nullable().optional(),
    coin_value: z.number().int().nonnegative().nullable().optional(),
    amount: z.number().positive().nullable().optional(),
    currency: z.string().min(3).max(8).nullable().optional(),
  })
  .superRefine((value, ctx) => {
    if ((value.amount == null) !== (value.currency == null)) {
      ctx.addIssue({
        code: 'custom',
        path: [value.amount == null ? 'amount' : 'currency'],
        message: 'Amount and currency must be provided together.',
      });
    }
  });

export const liveEventIngestResponseDtoSchema = z.object({
  event_id: z.string(),
  status: liveEventStatusSchema,
  duplicate: z.boolean(),
  actions_created: z.number(),
});
export type LiveEventIngestResponseDto = z.infer<
  typeof liveEventIngestResponseDtoSchema
>;

export const overlayActionDtoSchema = z.object({
  action_id: z.string(),
  animation_id: z.string().nullable(),
  line: z.string().nullable(),
  duration_ms: z.number().nullable(),
  priority: z.number(),
  expires_at: z.string().nullable(),
});
export type OverlayActionDto = z.infer<typeof overlayActionDtoSchema>;

export const listSchema = <T extends z.ZodType>(item: T) => z.array(item);
