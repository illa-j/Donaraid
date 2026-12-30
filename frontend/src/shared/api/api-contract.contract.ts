import { createHash, createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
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
  publicOverlayDtoSchema,
  streamSessionDtoSchema,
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
    ['/api/v1/users/me/live-channels', ['get', 'post']],
    ['/api/v1/users/me/live-channels/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/overlays', ['get', 'post']],
    ['/api/v1/users/me/overlays/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/overlays/{overlay_id}/rotate-token', ['post']],
    ['/api/v1/users/me/stream-sessions', ['get', 'post']],
    ['/api/v1/users/me/stream-sessions/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/live-triggers', ['get', 'post']],
    ['/api/v1/users/me/live-triggers/{record_id}', ['patch', 'delete']],
    ['/api/v1/users/me/live-events', ['get']],
    ['/api/v1/public/overlays/{token}', ['get']],
  ];

const REQUIRED_SCHEMA_FIELDS: Record<string, readonly string[]> = {
  UserSchema: ['id', 'first_name', 'telegram_id', 'google_sub', 'created_at'],
  WalletSchema: ['id', 'user_id', 'balance'],
  CharacterSchema: ['id', 'name', 'model_url', 'preview_url', 'is_public'],
  AnimationSchema: ['id', 'character_id', 'name', 'file_url', 'duration_ms'],
  CollectionSchema: ['id', 'name', 'character_ids'],
  GenerationSchema: ['id', 'type', 'status', 'prompt', 'credits_spent'],
  TransactionSchema: ['id', 'wallet_id', 'type', 'amount', 'balance_after'],
  PaymentSchema: ['id', 'credits', 'stars_amount', 'status'],
  OverlaySchema: ['id', 'character_id', 'token', 'is_active'],
  StreamSessionSchema: ['id', 'channel_id', 'overlay_id', 'status'],
  LiveTriggerSchema: ['id', 'event_type', 'event_key', 'is_enabled'],
  LiveEventSchema: ['id', 'session_id', 'event_type', 'status'],
  PublicOverlaySchema: ['id', 'character', 'animations'],
};

let cookieHeader = '';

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
      components?: { schemas?: Record<string, { properties?: object }> };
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
      ['/api/v1/users/me/stream-sessions', streamSessionDtoSchema.array()],
      ['/api/v1/users/me/live-triggers', liveTriggerDtoSchema.array()],
      ['/api/v1/users/me/live-events', liveEventDtoSchema.array()],
    ];
    for (const [pathname, schema] of listChecks) {
      expect(() => schema.parse(undefined)).toThrow();
      schema.parse(await apiGet(pathname));
    }

    const overlays = overlayDtoSchema
      .array()
      .parse(await apiGet('/api/v1/users/me/overlays'));
    const overlay = overlays.find((item) => item.is_active);
    expect(
      overlay,
      'seeded active overlay is required for contract test',
    ).toBeDefined();
    const publicOverlay = publicOverlayDtoSchema.parse(
      await apiGet(
        `/api/v1/public/overlays/${encodeURIComponent(overlay!.token)}`,
        false,
      ),
    );
    expect(publicOverlay.id).toBe(overlay!.id);
  });
});
