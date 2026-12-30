import { z } from 'zod';
import type { CharacterProviderId, GenerationOptions } from './types';
const livePlatformSchema = z.enum(['tiktok_live', 'youtube']);
const liveEventTypeSchema = z.enum(['gift', 'follow', 'paid_follow']);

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
    queue_ttl_seconds: wholeNumber(
      'Queue TTL must be a whole number of seconds (0 or more).',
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

export interface AnimationFormLimits {
  minDuration: number;
  maxDuration: number;
  maxPromptLength: number;
  maxClipNameLength: number;
}

export const DEFAULT_ANIMATION_FORM_LIMITS: AnimationFormLimits = {
  minDuration: 2,
  maxDuration: 10,
  maxPromptLength: 1024,
  maxClipNameLength: 40,
};

export function animationFormLimits(
  options: GenerationOptions,
): AnimationFormLimits {
  return {
    minDuration: options.animation_duration_seconds.min,
    maxDuration: options.animation_duration_seconds.max,
    maxPromptLength: options.max_prompt_length,
    maxClipNameLength: options.max_clip_name_length,
  };
}

const CLIP_NAME_PATTERN = /^[a-z0-9][a-z0-9_-]*$/;

export function createCharacterGenerationFormSchema(maxPromptLength = 1024) {
  return z.object({
    provider: z.enum(['hunyuan', 'hy3d36'], {
      error: 'Choose a character provider.',
    }),
    prompt: z
      .string()
      .trim()
      .min(1, 'Write a short prompt first.')
      .max(
        maxPromptLength,
        `Prompt must be ${maxPromptLength} characters or fewer.`,
      ),
    image: z
      .string()
      .nullable()
      .refine(
        (value) => Boolean(value),
        'Upload a photo so the model knows what to build.',
      ),
  });
}
export const characterGenerationFormSchema =
  createCharacterGenerationFormSchema();
export interface CharacterGenerationFormValues {
  provider: CharacterProviderId;
  prompt: string;
  image: string | null;
}

function animationFieldShape(limits: AnimationFormLimits) {
  return {
    prompt: z
      .string()
      .trim()
      .min(1, 'Write a short prompt first.')
      .max(
        limits.maxPromptLength,
        `Prompt must be ${limits.maxPromptLength} characters or fewer.`,
      ),
    duration_seconds: z
      .number({ error: 'Duration must be a whole number of seconds.' })
      .int('Duration must be a whole number of seconds.')
      .min(
        limits.minDuration,
        `Duration must be at least ${limits.minDuration} seconds.`,
      )
      .max(
        limits.maxDuration,
        `Duration must be ${limits.maxDuration} seconds or fewer.`,
      ),
    clip_name: z
      .string()
      .trim()
      .min(1, 'Clip name is required.')
      .max(
        limits.maxClipNameLength,
        `Clip name must be ${limits.maxClipNameLength} characters or fewer.`,
      )
      .regex(
        CLIP_NAME_PATTERN,
        'Use lowercase letters, numbers, _ or - (starting with a letter or number).',
      ),
    is_loop: z.boolean(),
  };
}

export function createAnimationGenerationFormSchema(
  limits: AnimationFormLimits = DEFAULT_ANIMATION_FORM_LIMITS,
) {
  return z.object({
    character_id: z.string().min(1, 'Choose a character for this animation.'),
    ...animationFieldShape(limits),
  });
}
export const animationGenerationFormSchema =
  createAnimationGenerationFormSchema();
export type AnimationGenerationFormValues = z.infer<
  typeof animationGenerationFormSchema
>;

export function createAnimationPromptFormSchema(
  limits: AnimationFormLimits = DEFAULT_ANIMATION_FORM_LIMITS,
) {
  return z.object(animationFieldShape(limits));
}
export const animationPromptFormSchema = createAnimationPromptFormSchema();
export type AnimationPromptFormValues = z.infer<
  typeof animationPromptFormSchema
>;

export const overlayFormSchema = z.object({
  character_id: z.string().min(1, 'Choose a character for the overlay.'),
  channel_id: z.string().min(1, 'Choose an active channel for the overlay.'),
});
export type OverlayFormValues = z.infer<typeof overlayFormSchema>;

export const createTestEventFormSchema = () =>
  z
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
      if (value.event_type === 'gift' && value.quantity !== '') {
        const parsed = Number(value.quantity);
        if (!Number.isInteger(parsed) || parsed < 1) {
          ctx.addIssue({
            code: 'custom',
            path: ['quantity'],
            message: 'Quantity must be a whole number of 1 or more.',
          });
        }
      }
      if (value.coin_value !== '') {
        const parsed = Number(value.coin_value);
        if (!Number.isInteger(parsed) || parsed < 0) {
          ctx.addIssue({
            code: 'custom',
            path: ['coin_value'],
            message: 'Coin value must be a whole number of 0 or more.',
          });
        }
      }
      const hasAmount = value.amount !== '';
      const hasCurrency = value.currency !== '';
      if (hasAmount !== hasCurrency) {
        ctx.addIssue({
          code: 'custom',
          path: [hasAmount ? 'currency' : 'amount'],
          message: 'Amount and currency must be provided together.',
        });
      }
      if (hasAmount) {
        const parsed = Number(value.amount);
        if (!Number.isFinite(parsed) || parsed <= 0) {
          ctx.addIssue({
            code: 'custom',
            path: ['amount'],
            message: 'Amount must be a number greater than 0.',
          });
        }
      }
      if (hasCurrency && !/^[A-Za-z]{3,8}$/.test(value.currency)) {
        ctx.addIssue({
          code: 'custom',
          path: ['currency'],
          message: 'Currency must be 3–8 letters, e.g. USD.',
        });
      }
    });
export type TestEventFormValues = z.infer<
  ReturnType<typeof createTestEventFormSchema>
>;
