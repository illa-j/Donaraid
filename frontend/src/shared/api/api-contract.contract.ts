import { createHash, createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { adminDtoSchema } from '@/app/admin/_lib/api/schemas';
import {
  animationDtoSchema,
  characterDtoSchema,
  collectionDtoSchema,
  generationDtoSchema,
  generationOptionsDtoSchema,
  liveChannelDtoSchema,
  liveEventDtoSchema,
  liveExtensionConnectionDtoSchema,
  liveTriggerDtoSchema,
  overlayDtoSchema,
  paymentDtoSchema,
  publicOverlayDtoSchema,
  transactionDtoSchema,
  userDtoSchema,
  walletDtoSchema,
} from '@/app/(dashboard)/_lib/api/schemas';

const API_URL = (
  process.env.CONTRACT_API_URL ?? 'http://127.0.0.1:8000'
).replace(/\/+$/, '');

function readInfraBotToken(): string {
  try {
    const file = readFileSync(
      path.resolve(process.cwd(), '../infra/.env'),
      'utf8',
    );
    const line = file
      .split(/\r?\n/)
      .find((entry) => entry.trim().startsWith('TELEGRAM_BOT_TOKEN='));
    if (!line) return '';
    return line
      .slice(line.indexOf('=') + 1)
      .trim()
      .replace(/^["']|["']$/g, '');
  } catch {
    return '';
  }
}

const BOT_TOKEN =
  process.env.CONTRACT_TELEGRAM_BOT_TOKEN ||
  readInfraBotToken() ||
  '123456:local-dev-telegram-bot-token';

const REQUIRED_OPERATIONS: ReadonlyArray<readonly [string, readonly string[]]> =
  [
    ['/api/v1/users/me', ['get', 'patch']],
    ['/api/v1/users/auth/google/start', ['get']],
    ['/api/v1/users/auth/google/callback', ['get']],
    ['/api/v1/users/auth/telegram/start', ['get']],
    ['/api/v1/users/auth/telegram/callback', ['get']],
    ['/api/v1/users/auth/refresh', ['post']],
    ['/api/v1/users/auth/logout', ['post']],
    ['/api/v1/users/me/wallet', ['get']],
    ['/api/v1/users/me/transactions', ['get']],
    ['/api/v1/users/me/payments', ['get']],
    ['/api/v1/users/me/payments/stars', ['post']],
    ['/api/v1/users/me/characters', ['get', 'post']],
    ['/api/v1/users/me/characters/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/animations', ['get', 'post']],
    ['/api/v1/users/me/animations/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/collections', ['get', 'post']],
    ['/api/v1/users/me/collections/{record_id}', ['patch', 'delete']],
    [
      '/api/v1/users/me/collections/{collection_id}/characters/{character_id}',
      ['post', 'delete'],
    ],
    ['/api/v1/users/me/generations', ['get', 'post']],
    ['/api/v1/users/me/generations/character', ['post']],
    ['/api/v1/users/me/generations/{generation_id}', ['get']],
    ['/api/v1/users/me/generations/{generation_id}/retry', ['post']],
    ['/api/v1/generations/options', ['get']],
    ['/api/v1/users/me/live-channels', ['get', 'post']],
    ['/api/v1/users/me/live-channels/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/overlays', ['get', 'post']],
    ['/api/v1/users/me/overlays/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/overlays/{overlay_id}/rotate-token', ['post']],
    ['/api/v1/users/me/overlays/{overlay_id}/rotate-ingest-token', ['post']],
    ['/api/v1/users/me/overlays/{overlay_id}/test-event', ['post']],
    ['/api/v1/live/ingest', ['post']],
    ['/api/v1/live/extension/catalog', ['get']],
    ['/api/v1/live/extension/pair', ['post']],
    ['/api/v1/users/me/live-extensions', ['get']],
    ['/api/v1/users/me/live-extensions/pairing-codes', ['post']],
    ['/api/v1/users/me/live-extensions/{connection_id}', ['delete']],
    ['/api/v1/users/me/live-triggers', ['get', 'post']],
    ['/api/v1/users/me/live-triggers/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/live-events', ['get']],
    ['/api/v1/public/overlays/{token}', ['get']],
    ['/api/v1/admins/login', ['post']],
    ['/api/v1/admins/refresh', ['post']],
    ['/api/v1/admins/logout', ['post']],
    ['/api/v1/admins/me', ['get']],
    ['/api/v1/admins/change-password', ['post']],
    ['/api/v1/admins', ['get', 'post']],
    ['/api/v1/admins/count', ['get']],
    ['/api/v1/admins/{record_id}', ['get', 'patch', 'delete']],
    ['/api/v1/users', ['get', 'post']],
    ['/api/v1/users/count', ['get']],
    ['/api/v1/users/{record_id}', ['get', 'patch', 'delete']],
    ['/api/v1/users/{record_id}/block', ['post']],
    ['/api/v1/users/{record_id}/unblock', ['post']],
    ['/api/v1/wallets', ['get']],
    ['/api/v1/wallets/count', ['get']],
    ['/api/v1/wallets/{user_id}/adjustments', ['post']],
    ['/api/v1/payments', ['get']],
    ['/api/v1/payments/count', ['get']],
    ['/api/v1/transactions', ['get']],
    ['/api/v1/transactions/count', ['get']],
    ['/api/v1/characters', ['get', 'post']],
    ['/api/v1/characters/count', ['get']],
    ['/api/v1/characters/{record_id}', ['get', 'patch', 'delete']],
    ['/api/v1/animations', ['get', 'post']],
    ['/api/v1/collections', ['get', 'post']],
    ['/api/v1/generations', ['get', 'post']],
    ['/api/v1/live-channels', ['get', 'post']],
    ['/api/v1/overlays', ['get', 'post']],
    ['/api/v1/live-triggers', ['get', 'post']],
    ['/api/v1/live-events', ['get']],
  ];

const REQUIRED_SCHEMA_FIELDS: Record<string, readonly string[]> = {
  UserSchema: ['id', 'first_name', 'telegram_id', 'google_sub', 'created_at'],
  WalletSchema: ['id', 'user_id', 'balance'],
  CharacterSchema: [
    'id',
    'name',
    'model_url',
    'preview_url',
    'rig_fbx_url',
    'rigged_model_url',
    'is_rigged',
    'is_public',
  ],
  AnimationSchema: [
    'id',
    'character_id',
    'name',
    'file_url',
    'duration_ms',
    'clip_name',
    'is_loop',
  ],
  CollectionSchema: ['id', 'name', 'character_ids'],
  GenerationSchema: [
    'id',
    'type',
    'status',
    'prompt',
    'credits_spent',
    'provider',
    'stage',
    'progress',
    'duration_seconds',
    'duration_ms',
    'clip_name',
    'is_loop',
    'result',
  ],
  GenerationOptionsSchema: [
    'character_providers',
    'animation_cost_credits',
    'animation_duration_seconds',
    'max_prompt_length',
    'max_clip_name_length',
  ],
  GenerationProviderOptionSchema: ['id', 'label', 'cost_credits'],
  UserOverlayCreateSchema: ['character_id', 'channel_id'],
  UserLiveTriggerCreateSchema: [
    'character_id',
    'platform',
    'event_type',
    'event_key',
    'event_name',
    'queue_ttl_seconds',
  ],
  TransactionSchema: ['id', 'wallet_id', 'type', 'amount', 'balance_after'],
  PaymentSchema: ['id', 'credits', 'stars_amount', 'status'],
  OverlaySchema: [
    'id',
    'character_id',
    'channel_id',
    'token',
    'ingest_token',
    'is_active',
  ],
  LiveTriggerSchema: [
    'id',
    'event_type',
    'event_key',
    'queue_ttl_seconds',
    'is_enabled',
  ],
  LiveEventSchema: ['id', 'overlay_id', 'event_type', 'status', 'occurred_at'],
  LiveEventIngestSchema: [
    'type',
    'event_key',
    'event_id',
    'event_name',
    'occurred_at',
    'actor_username',
    'quantity',
    'coin_value',
    'amount',
    'currency',
  ],
  LiveEventIngestResponseSchema: [
    'event_id',
    'status',
    'duplicate',
    'actions_created',
  ],
  PublicOverlaySchema: [
    'id',
    'character_id',
    'channel_id',
    'character',
    'animations',
  ],
  AdminSchema: ['id', 'username', 'is_owner', 'created_at', 'updated_at'],
};

let cookieHeader = '';
let adminCookieHeader = '';

function signTelegramPayload(payload: Record<string, string>): string {
  const fields = Object.fromEntries(
    Object.entries(payload).map(([key, value]) => [key, String(value)]),
  );
  const checkString = Object.keys(fields)
    .sort()
    .map((key) => `${key}=${fields[key]}`)
    .join('\n');
  const secret = createHash('sha256').update(BOT_TOKEN).digest();
  return createHmac('sha256', secret).update(checkString).digest('hex');
}

async function apiGet(
  pathname: string,
  authenticated = true,
): Promise<unknown> {
  const response = await fetch(`${API_URL}${pathname}`, {
    headers: authenticated && cookieHeader ? { cookie: cookieHeader } : {},
  });
  expect(response.ok, `GET ${pathname} -> ${response.status}`).toBe(true);
  return response.json();
}

beforeAll(async () => {
  const payload = {
    id: process.env.CONTRACT_TELEGRAM_ID ?? '900001',
    first_name: process.env.CONTRACT_FIRST_NAME ?? 'Dev Creator',
    username: process.env.CONTRACT_USERNAME ?? 'dev_creator',
    language_code: 'en',
    auth_date: String(Math.floor(Date.now() / 1000)),
  };
  const response = await fetch(`${API_URL}/api/v1/users/auth/telegram`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      ...payload,
      id: Number(payload.id),
      auth_date: Number(payload.auth_date),
      hash: signTelegramPayload(payload),
    }),
  });
  expect(response.status, await response.text()).toBe(204);
  cookieHeader = response.headers
    .getSetCookie()
    .map((header) => header.split(';')[0])
    .join('; ');
});

describe('FastAPI contract', () => {
  it('exposes every endpoint and DTO field used by the frontend', async () => {
    const document = (await apiGet('/openapi.json', false)) as {
      paths?: Record<string, Record<string, unknown>>;
      components?: {
        schemas?: Record<
          string,
          {
            properties?: Record<string, unknown>;
            enum?: unknown;
            required?: unknown;
          }
        >;
      };
    };
    const problems: string[] = [];
    for (const [pathKey, methods] of REQUIRED_OPERATIONS) {
      for (const method of methods) {
        if (!document.paths?.[pathKey]?.[method]) {
          problems.push(`Missing endpoint: ${method.toUpperCase()} ${pathKey}`);
        }
      }
    }
    for (const [schemaName, fields] of Object.entries(REQUIRED_SCHEMA_FIELDS)) {
      const properties =
        document.components?.schemas?.[schemaName]?.properties ?? {};
      for (const field of fields) {
        if (!(field in properties)) {
          problems.push(`Missing DTO field: ${schemaName}.${field}`);
        }
      }
    }
    expect(problems).toEqual([]);

    const schemas = document.components?.schemas;
    expect(schemas?.GenerationProvider?.enum).toEqual(['hunyuan', 'hymotion']);
    expect(schemas?.LiveEventType?.enum).toEqual([
      'gift',
      'follow',
      'paid_follow',
    ]);
    expect(schemas?.UserOverlayCreateSchema?.required).toContain('channel_id');
    expect(document.paths).not.toHaveProperty('/api/v1/uploads/presign');
    expect(
      document.paths?.['/api/v1/users/me/generations/character']?.post,
    ).toBeDefined();
    expect(
      JSON.stringify(
        document.paths?.['/api/v1/users/me/generations/character']?.post,
      ),
    ).toContain('multipart/form-data');
    expect(schemas?.UserLiveTriggerCreateSchema?.properties).not.toHaveProperty(
      'cooldown_seconds',
    );
  });

  it('validates live seeded responses with the frontend Zod schemas', async () => {
    const user = userDtoSchema.parse(await apiGet('/api/v1/users/me'));
    expect(user.first_name).toBeTruthy();
    walletDtoSchema.parse(await apiGet('/api/v1/users/me/wallet'));

    const listChecks: ReadonlyArray<
      readonly [string, { parse: (value: unknown) => unknown[] }]
    > = [
      ['/api/v1/users/me/transactions', transactionDtoSchema.array()],
      ['/api/v1/users/me/payments', paymentDtoSchema.array()],
      ['/api/v1/users/me/characters', characterDtoSchema.array()],
      ['/api/v1/users/me/animations', animationDtoSchema.array()],
      ['/api/v1/users/me/collections', collectionDtoSchema.array()],
      ['/api/v1/users/me/generations', generationDtoSchema.array()],
      ['/api/v1/users/me/live-channels', liveChannelDtoSchema.array()],
      ['/api/v1/users/me/overlays', overlayDtoSchema.array()],
      ['/api/v1/users/me/live-triggers', liveTriggerDtoSchema.array()],
      ['/api/v1/users/me/live-events', liveEventDtoSchema.array()],
      [
        '/api/v1/users/me/live-extensions',
        liveExtensionConnectionDtoSchema.array(),
      ],
    ];
    for (const [pathname, schema] of listChecks) {
      expect(() => schema.parse(undefined)).toThrow();
      schema.parse(await apiGet(pathname));
    }

    const options = generationOptionsDtoSchema.parse(
      await apiGet('/api/v1/generations/options'),
    );
    expect(options.character_providers.length).toBeGreaterThan(0);
    expect(
      options.character_providers.some((provider) => provider.id === 'hunyuan'),
    ).toBe(true);
    expect(
      options.character_providers.some(
        (provider) => String(provider.id) === 'hy3d36',
      ),
    ).toBe(false);
    expect(options.animation_duration_seconds.min).toBeGreaterThan(0);

    const overlays = overlayDtoSchema
      .array()
      .parse(await apiGet('/api/v1/users/me/overlays'));
    const overlay = overlays.find((item) => item.is_active);
    expect(
      overlay,
      'seeded active overlay is required for contract test',
    ).toBeDefined();
    expect(overlay!.channel_id).toBeTruthy();
    const publicOverlay = publicOverlayDtoSchema.parse(
      await apiGet(
        `/api/v1/public/overlays/${encodeURIComponent(overlay!.token)}`,
        false,
      ),
    );
    expect(publicOverlay.id).toBe(overlay!.id);
    expect(publicOverlay.channel_id).toBe(overlay!.channel_id);
  });
});

describe('Admin API contract', () => {
  it('logs in as the seeded owner and validates admin DTOs and lists', async () => {
    const username = process.env.CONTRACT_ADMIN_USERNAME ?? 'admin';
    const password = process.env.CONTRACT_ADMIN_PASSWORD ?? 'Admin12345';
    const login = await fetch(`${API_URL}/api/v1/admins/login`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    expect(login.status, await login.text()).toBe(204);
    adminCookieHeader = login.headers
      .getSetCookie()
      .map((header) => header.split(';')[0])
      .join('; ');
    expect(adminCookieHeader).toContain('donaraid_admin_access');

    const adminGet = async (pathname: string) => {
      const response = await fetch(`${API_URL}${pathname}`, {
        headers: { cookie: adminCookieHeader },
      });
      expect(response.ok, `GET ${pathname} -> ${response.status}`).toBe(true);
      return response.json();
    };

    const me = adminDtoSchema.parse(await adminGet('/api/v1/admins/me'));
    expect(me.is_owner).toBe(true);
    adminDtoSchema.array().parse(await adminGet('/api/v1/admins'));
    userDtoSchema.array().parse(await adminGet('/api/v1/users'));
    characterDtoSchema.array().parse(await adminGet('/api/v1/characters'));
    walletDtoSchema.array().parse(await adminGet('/api/v1/wallets'));
    paymentDtoSchema.array().parse(await adminGet('/api/v1/payments'));
    transactionDtoSchema.array().parse(await adminGet('/api/v1/transactions'));
    overlayDtoSchema.array().parse(await adminGet('/api/v1/overlays'));
    liveTriggerDtoSchema.array().parse(await adminGet('/api/v1/live-triggers'));
    liveEventDtoSchema.array().parse(await adminGet('/api/v1/live-events'));
  });
});
