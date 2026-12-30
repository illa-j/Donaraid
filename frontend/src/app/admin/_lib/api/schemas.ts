import { z } from 'zod';
import {
  animationDtoSchema,
  characterDtoSchema,
  collectionDtoSchema,
  generationDtoSchema,
  liveChannelDtoSchema,
  liveEventDtoSchema,
  liveTriggerDtoSchema,
  overlayDtoSchema,
  paymentDtoSchema,
  transactionDtoSchema,
  userDtoSchema,
  walletDtoSchema,
} from '@/app/(dashboard)/_lib/api/schemas';

export const adminDtoSchema = z.object({
  id: z.string(),
  username: z.string(),
  is_owner: z.boolean(),
  created_at: z.string().nullable().optional(),
  updated_at: z.string().nullable().optional(),
});
export type AdminDto = z.infer<typeof adminDtoSchema>;

export const adminListSchema = z.array(adminDtoSchema);
export const adminCountSchema = z.number();
export const userListSchema = z.array(userDtoSchema);
export const walletListSchema = z.array(walletDtoSchema);
export const paymentListSchema = z.array(paymentDtoSchema);
export const transactionListSchema = z.array(transactionDtoSchema);

export const adminLoginSchema = z.object({
  username: z.string().trim().min(2, 'Username must be at least 2 characters.'),
  password: z.string().min(1, 'Password is required.'),
});
export type AdminLoginValues = z.infer<typeof adminLoginSchema>;

export const adminCreateSchema = z.object({
  username: z
    .string()
    .trim()
    .min(2, 'Username must be at least 2 characters.')
    .max(100, 'Username must be 100 characters or fewer.'),
  password: z
    .string()
    .min(8, 'Password must contain at least 8 characters.')
    .max(128, 'Password must not exceed 128 characters.'),
  is_owner: z.boolean(),
});
export type AdminCreateValues = z.infer<typeof adminCreateSchema>;

export const adminUpdateSchema = z.object({
  username: z
    .string()
    .trim()
    .min(2, 'Username must be at least 2 characters.')
    .max(100, 'Username must be 100 characters or fewer.'),
  password: z.string().max(128).optional(),
  is_owner: z.boolean().optional(),
});

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, 'Current password is required.'),
    new_password: z
      .string()
      .min(8, 'Password must contain at least 8 characters.')
      .max(128, 'Password must not exceed 128 characters.'),
    confirm_password: z.string().min(1, 'Confirm the new password.'),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    path: ['confirm_password'],
    message: 'Passwords do not match.',
  });
export type ChangePasswordValues = z.infer<typeof changePasswordSchema>;

export const userUpdateSchema = z.object({
  first_name: z.string().trim().min(1, 'First name is required.').max(255),
  last_name: z.string().trim().max(255),
  username: z.string().trim().max(255),
  google_email: z.union([z.string().trim().email(), z.literal('')]),
  photo_url: z.union([z.string().trim().url(), z.literal('')]),
});
export type UserUpdateValues = z.infer<typeof userUpdateSchema>;

export const walletAdjustmentSchema = z.object({
  amount: z.coerce
    .number()
    .int()
    .refine((value) => value !== 0, {
      message: 'Amount must not be zero.',
    }),
  reason: z.string().trim().min(3, 'Reason must be at least 3 characters.'),
});
export type WalletAdjustmentValues = z.infer<typeof walletAdjustmentSchema>;

export type AdminRecord = Record<string, unknown> & { readonly id: string };

export interface AdminResourceColumn {
  readonly key: string;
  readonly label: string;
}

export interface AdminResourceConfig {
  readonly key: AdminResourceKey;
  readonly label: string;
  readonly pluralLabel: string;
  readonly path: string;
  readonly schema: z.ZodType<AdminRecord>;
  readonly columns: readonly AdminResourceColumn[];
  readonly titleField: string;
  readonly searchFields: readonly string[];
  readonly readOnly?: boolean;
}

export type AdminResourceKey =
  | 'characters'
  | 'animations'
  | 'collections'
  | 'generations'
  | 'live-channels'
  | 'overlays'
  | 'live-triggers'
  | 'live-events';

function resource(config: {
  readonly key: AdminResourceKey;
  readonly label: string;
  readonly pluralLabel: string;
  readonly path: string;
  readonly schema: unknown;
  readonly columns: readonly AdminResourceColumn[];
  readonly titleField: string;
  readonly searchFields: readonly string[];
  readonly readOnly?: boolean;
}): AdminResourceConfig {
  return {
    ...config,
    schema: config.schema as z.ZodType<AdminRecord>,
  };
}

export const ADMIN_RESOURCES: Readonly<
  Record<AdminResourceKey, AdminResourceConfig>
> = {
  characters: resource({
    key: 'characters',
    label: 'Character',
    pluralLabel: 'Characters',
    path: '/characters',
    schema: characterDtoSchema,
    titleField: 'name',
    searchFields: ['name', 'description', 'user_id'],
    columns: [
      { key: 'name', label: 'Name' },
      { key: 'user_id', label: 'Owner' },
      { key: 'is_public', label: 'Public' },
      { key: 'created_at', label: 'Created' },
    ],
  }),
  animations: resource({
    key: 'animations',
    label: 'Animation',
    pluralLabel: 'Animations',
    path: '/animations',
    schema: animationDtoSchema,
    titleField: 'name',
    searchFields: ['name', 'description', 'character_id'],
    columns: [
      { key: 'name', label: 'Name' },
      { key: 'character_id', label: 'Character' },
      { key: 'duration_ms', label: 'Duration' },
      { key: 'created_at', label: 'Created' },
    ],
  }),
  collections: resource({
    key: 'collections',
    label: 'Collection',
    pluralLabel: 'Collections',
    path: '/collections',
    schema: collectionDtoSchema,
    titleField: 'name',
    searchFields: ['name', 'description', 'user_id'],
    columns: [
      { key: 'name', label: 'Name' },
      { key: 'user_id', label: 'Owner' },
      { key: 'is_public', label: 'Public' },
      { key: 'created_at', label: 'Created' },
    ],
  }),
  generations: resource({
    key: 'generations',
    label: 'Generation',
    pluralLabel: 'Generations',
    path: '/generations',
    schema: generationDtoSchema,
    titleField: 'prompt',
    searchFields: ['prompt', 'status', 'type', 'user_id'],
    columns: [
      { key: 'type', label: 'Type' },
      { key: 'status', label: 'Status' },
      { key: 'prompt', label: 'Prompt' },
      { key: 'credits_spent', label: 'Credits' },
      { key: 'created_at', label: 'Created' },
    ],
  }),
  'live-channels': resource({
    key: 'live-channels',
    label: 'Channel',
    pluralLabel: 'Channels',
    path: '/live-channels',
    schema: liveChannelDtoSchema,
    titleField: 'display_name',
    searchFields: ['display_name', 'handle', 'external_channel_id', 'user_id'],
    columns: [
      { key: 'platform', label: 'Platform' },
      { key: 'display_name', label: 'Name' },
      { key: 'handle', label: 'Handle' },
      { key: 'is_active', label: 'Active' },
      { key: 'user_id', label: 'Owner' },
    ],
  }),
  overlays: resource({
    key: 'overlays',
    label: 'Overlay',
    pluralLabel: 'Overlays',
    path: '/overlays',
    schema: overlayDtoSchema,
    titleField: 'id',
    searchFields: ['id', 'character_id', 'channel_id', 'user_id', 'token'],
    columns: [
      { key: 'id', label: 'ID' },
      { key: 'character_id', label: 'Character' },
      { key: 'channel_id', label: 'Channel' },
      { key: 'is_active', label: 'Active' },
      { key: 'user_id', label: 'Owner' },
    ],
  }),
  'live-triggers': resource({
    key: 'live-triggers',
    label: 'Trigger',
    pluralLabel: 'Triggers',
    path: '/live-triggers',
    schema: liveTriggerDtoSchema,
    titleField: 'event_name',
    searchFields: [
      'event_name',
      'event_key',
      'platform',
      'event_type',
      'user_id',
    ],
    columns: [
      { key: 'event_name', label: 'Name' },
      { key: 'platform', label: 'Platform' },
      { key: 'event_type', label: 'Type' },
      { key: 'event_key', label: 'Event key' },
      { key: 'queue_ttl_seconds', label: 'Queue TTL' },
      { key: 'is_enabled', label: 'Enabled' },
      { key: 'user_id', label: 'Owner' },
    ],
  }),
  'live-events': resource({
    key: 'live-events',
    label: 'Event',
    pluralLabel: 'Live events',
    path: '/live-events',
    schema: liveEventDtoSchema,
    titleField: 'event_name',
    searchFields: [
      'event_name',
      'event_key',
      'overlay_id',
      'event_type',
      'actor_username',
      'status',
    ],
    columns: [
      { key: 'event_name', label: 'Event' },
      { key: 'overlay_id', label: 'Overlay' },
      { key: 'event_type', label: 'Type' },
      { key: 'actor_username', label: 'Actor' },
      { key: 'status', label: 'Status' },
      { key: 'occurred_at', label: 'Occurred' },
    ],
    readOnly: true,
  }),
};

export function parseAdminResource(
  key: AdminResourceKey,
  data: unknown,
): AdminRecord[] {
  return z.array(ADMIN_RESOURCES[key].schema).parse(data);
}

export function parseAdminRecord(
  key: AdminResourceKey,
  data: unknown,
): AdminRecord {
  return ADMIN_RESOURCES[key].schema.parse(data);
}

export {
  adminLoginSchema as loginSchema,
  userDtoSchema,
  walletDtoSchema,
  paymentDtoSchema,
  transactionDtoSchema,
};
export type {
  UserDto,
  WalletDto,
  PaymentDto,
  TransactionDto,
} from '@/app/(dashboard)/_lib/api/schemas';
