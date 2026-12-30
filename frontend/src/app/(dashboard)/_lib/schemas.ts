import { z } from 'zod';
import type { LivePlatform } from './types';

const livePlatformSchema = z.enum(['tiktok_live', 'youtube']);
const liveEventTypeSchema = z.enum([
  'gift',
  'subscription',
  'paid_subscription',
]);

const wholeNumber = (message: string) =>
  z
    .number({ error: message })
    .refine((value) => Number.isInteger(value) && value >= 0, {
      message,
    });

/* ------------------------------- forms ----------------------------------- */

export const profileFormSchema = z.object({
  first_name: z
    .string()
    .trim()
    .min(1, 'First name is required.')
    .max(255, 'First name must be 255 characters or fewer.'),
  last_name: z
    .string()
    .trim()
    .max(255, 'Last name must be 255 characters or fewer.'),
  username: z
    .string()
    .trim()
    .max(255, 'Username must be 255 characters or fewer.'),
  language_code: z.string().trim(),
});
export type ProfileFormValues = z.infer<typeof profileFormSchema>;

export const channelFormSchema = z.object({
  platform: livePlatformSchema,
  external_channel_id: z
    .string()
    .trim()
    .min(1, 'External channel ID is required.')
    .max(255, 'External channel ID must be 255 characters or fewer.'),
  display_name: z
    .string()
    .trim()
    .max(255, 'Display name must be 255 characters or fewer.'),
  handle: z.string().trim().max(255, 'Handle must be 255 characters or fewer.'),
  avatar_url: z
    .string()
    .trim()
    .max(1024, 'Avatar URL must be 1024 characters or fewer.')
    .refine(
      (value) => !value || /^https?:\/\/\S+$/i.test(value),
      'Avatar URL must start with http:// or https://.',
    ),
});
export type ChannelFormValues = z.infer<typeof channelFormSchema>;

export const triggerFormSchema = z
  .object({
    character_id: z.string().min(1, 'Choose a character for this trigger.'),
    platform: livePlatformSchema,
    event_type: liveEventTypeSchema,
    event_key: z
      .string()
      .trim()
      .min(1, 'Event key is required.')
      .max(100, 'Event key must be 100 characters or fewer.'),
    event_name: z
      .string()
      .trim()
      .min(1, 'Event name is required.')
      .max(100, 'Event name must be 100 characters or fewer.'),
    animation_id: z.string(),
    line: z.string().trim().max(500, 'Line must be 500 characters or fewer.'),
    cooldown_seconds: wholeNumber(
      'Cooldown must be a whole number of seconds (0 or more).',
    ),
    priority: wholeNumber('Priority must be a whole number (0 or more).'),
    is_enabled: z.boolean(),
  })
  .superRefine((value, ctx) => {
    if (!value.animation_id && !value.line) {
      ctx.addIssue({
        code: 'custom',
        path: ['line'],
        message: 'Add an animation or a line for the trigger to play.',
      });
    }
  });
export type TriggerFormValues = z.infer<typeof triggerFormSchema>;

export const characterProfileFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Character name is required.')
    .max(100, 'Character name must be 100 characters or fewer.'),
  description: z
    .string()
    .trim()
    .max(500, 'Description must be 500 characters or fewer.'),
  is_public: z.boolean(),
});
export type CharacterProfileFormValues = z.infer<
  typeof characterProfileFormSchema
>;

export const collectionFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Collection name is required.')
    .max(100, 'Collection name must be 100 characters or fewer.'),
  description: z
    .string()
    .trim()
    .max(500, 'Description must be 500 characters or fewer.'),
  is_public: z.boolean(),
});
export type CollectionFormValues = z.infer<typeof collectionFormSchema>;

const promptSchema = z
  .string()
  .trim()
  .min(1, 'Write a short prompt first.')
  .max(1024, 'Prompt must be 1024 characters or fewer.');

export const characterGenerationFormSchema = z.object({
  prompt: promptSchema,
  image: z
    .string()
    .nullable()
    .refine(
      (value) => Boolean(value),
      'Upload a photo so the model knows what to build.',
    ),
});
export type CharacterGenerationFormValues = z.infer<
  typeof characterGenerationFormSchema
>;

export const animationGenerationFormSchema = z.object({
  character_id: z.string().min(1, 'Choose a character for this animation.'),
  prompt: promptSchema,
});
export type AnimationGenerationFormValues = z.infer<
  typeof animationGenerationFormSchema
>;

export const animationPromptFormSchema = z.object({
  prompt: promptSchema,
});
export type AnimationPromptFormValues = z.infer<
  typeof animationPromptFormSchema
>;

export const overlayFormSchema = z.object({
  character_id: z.string().min(1, 'Choose a character for the overlay.'),
});
export type OverlayFormValues = z.infer<typeof overlayFormSchema>;

export const goLiveFormSchema = z.object({
  channel_id: z
    .string()
    .min(1, 'Connect and activate a channel before going live.'),
  overlay_id: z
    .string()
    .min(1, 'Create and activate an overlay before going live.'),
  title: z
    .string()
    .trim()
    .max(255, 'Stream title must be 255 characters or fewer.'),
});
export type GoLiveFormValues = z.infer<typeof goLiveFormSchema>;

export function createTestEventFormSchema(platform: LivePlatform) {
  return z
    .object({
      event_type: liveEventTypeSchema,
      event_key: z
        .string()
        .trim()
        .min(1, 'Event key is required.')
        .max(100, 'Event key must be 100 characters or fewer.'),
      event_name: z
        .string()
        .trim()
        .max(100, 'Event name must be 100 characters or fewer.'),
      actor_username: z
        .string()
        .trim()
        .max(255, 'Viewer username must be 255 characters or fewer.'),
      external_event_id: z
        .string()
        .trim()
        .max(255, 'External event ID must be 255 characters or fewer.'),
      quantity: z.string().trim(),
      coin_value: z.string().trim(),
      amount: z.string().trim(),
      currency: z
        .string()
        .trim()
        .max(8, 'Currency must be 8 characters or fewer.'),
    })
    .superRefine((value, ctx) => {
      if (value.event_type === 'gift') {
        const parsed =
          value.quantity === '' ? Number.NaN : Number(value.quantity);
        if (!Number.isInteger(parsed) || parsed < 1) {
          ctx.addIssue({
            code: 'custom',
            path: ['quantity'],
            message: 'Quantity must be a whole number of 1 or more.',
          });
        }
      }
      const usesCoins =
        platform === 'tiktok_live' && value.event_type === 'gift';
      if (usesCoins && value.coin_value !== '') {
        const parsed = Number(value.coin_value);
        if (!Number.isInteger(parsed) || parsed < 0) {
          ctx.addIssue({
            code: 'custom',
            path: ['coin_value'],
            message: 'Coin value must be a whole number of 0 or more.',
          });
        }
      }
      const usesAmount =
        platform === 'youtube' &&
        (value.event_type === 'gift' ||
          value.event_type === 'paid_subscription');
      if (usesAmount && value.amount !== '') {
        const parsed = Number(value.amount);
        if (!Number.isFinite(parsed) || parsed <= 0) {
          ctx.addIssue({
            code: 'custom',
            path: ['amount'],
            message: 'Amount must be a number greater than 0.',
          });
        }
      }
    });
}
export type TestEventFormValues = z.infer<
  ReturnType<typeof createTestEventFormSchema>
>;
