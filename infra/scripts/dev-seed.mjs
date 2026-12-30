#!/usr/bin/env node
/**
 * Seed a local Dev Creator account through the public REST API.
 * Idempotent: existing records are reused by natural key.
 * Uses the cookie + CSRF session issued by the backend.
 *
 * Usage:
 *   node infra/scripts/dev-seed.mjs
 *   node infra/scripts/dev-seed.mjs --api-url http://127.0.0.1:8000
 */
import {
  apiRequest,
  describeCookieJar,
  loadInfraEnv,
  loginTelegramUser,
  resolveApiUrl,
} from './lib/telegram-auth.mjs';

const SEED_OVERLAY_TOKEN =
  'cf00ba034b3265d60baabdc16167c4be084735771ada5d073014e37b557bcf1c';

function parseArgs(argv) {
  const options = {};
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (!arg.startsWith('--')) continue;
    const key = arg.slice(2);
    const next = argv[index + 1];
    if (next === undefined || next.startsWith('--')) {
      options[key] = true;
    } else {
      options[key] = next;
      index += 1;
    }
  }
  return options;
}

const args = parseArgs(process.argv.slice(2));
const env = await loadInfraEnv();
const apiUrl = resolveApiUrl(env, args['api-url']);

const { cookieJar } = await loginTelegramUser(apiUrl, env);
const request = (path, options) => apiRequest(apiUrl, cookieJar, path, options);
const created = [];
const reused = [];

async function ensure(listPath, collection, match, body, label) {
  const existing = collection.find(match);
  if (existing) {
    reused.push(label);
    return existing;
  }
  const record = await request(listPath, { method: 'POST', body });
  collection.push(record);
  created.push(label);
  return record;
}

const assetsBase = 'https://cdn.donaraid.example';

const characters = await request('/api/v1/users/me/characters');
const bolt = await ensure(
  '/api/v1/users/me/characters',
  characters,
  (character) => character.name === 'Bolt',
  {
    name: 'Bolt',
    description:
      'The friendly studio robot. Waves hello, hypes chat and turns every gift into a tiny show.',
    model_url: `${assetsBase}/characters/bolt.glb`,
    preview_url: `${assetsBase}/characters/bolt-cutout.webp`,
    is_public: true,
  },
  'character Bolt',
);

const animations = await request('/api/v1/users/me/animations');
const animationSpecs = [
  {
    name: 'Wave hello',
    description: 'A friendly wave to greet new viewers.',
    duration_ms: 3500,
  },
  {
    name: 'Happy dance',
    description: 'A celebratory dance for bigger gifts.',
    duration_ms: 4000,
  },
  {
    name: 'Spin jump',
    description: 'A bouncy jump and flip for rocket-level moments.',
    duration_ms: 3000,
  },
];
const animationByName = new Map();
for (const spec of animationSpecs) {
  const animation = await ensure(
    '/api/v1/users/me/animations',
    animations,
    (item) => item.character_id === bolt.id && item.name === spec.name,
    {
      character_id: bolt.id,
      name: spec.name,
      description: spec.description,
      file_url: `${assetsBase}/characters/bolt.glb`,
      duration_ms: spec.duration_ms,
    },
    `animation ${spec.name}`,
  );
  animationByName.set(spec.name, animation);
}

const collections = await request('/api/v1/users/me/collections');
await ensure(
  '/api/v1/users/me/collections',
  collections,
  (collection) => collection.name === 'Favorites',
  {
    name: 'Favorites',
    description: 'My go-to characters for live streams.',
    is_public: false,
  },
  'collection Favorites',
);

const channels = await request('/api/v1/users/me/live-channels');
const tiktokChannel = await ensure(
  '/api/v1/users/me/live-channels',
  channels,
  (channel) =>
    channel.platform === 'tiktok_live' &&
    channel.external_channel_id === 'tt_demo_101',
  {
    platform: 'tiktok_live',
    external_channel_id: 'tt_demo_101',
    handle: '@donaraid',
    display_name: 'Donaraid Live',
    is_active: true,
  },
  'channel tiktok',
);
await ensure(
  '/api/v1/users/me/live-channels',
  channels,
  (channel) =>
    channel.platform === 'youtube' &&
    channel.external_channel_id === 'UC_demo_101',
  {
    platform: 'youtube',
    external_channel_id: 'UC_demo_101',
    handle: '@donaraid',
    display_name: 'Donaraid on YouTube',
    is_active: true,
  },
  'channel youtube',
);

const overlays = await request('/api/v1/users/me/overlays');
let overlay = await ensure(
  '/api/v1/users/me/overlays',
  overlays,
  (item) => item.character_id === bolt.id,
  {
    character_id: bolt.id,
    token: SEED_OVERLAY_TOKEN,
    is_active: true,
  },
  'overlay Bolt',
);
if (overlay.token !== SEED_OVERLAY_TOKEN) {
  overlay = await request(`/api/v1/users/me/overlays/${overlay.id}`, {
    method: 'PATCH',
    body: { token: SEED_OVERLAY_TOKEN },
  });
}

const triggers = await request('/api/v1/users/me/live-triggers');
const triggerSpecs = [
  {
    platform: 'tiktok_live',
    event_type: 'gift',
    event_key: 'rose',
    event_name: 'Rose',
    animation: 'Wave hello',
    line: 'Aww, a rose for me? You are making my LEDs blush.',
    cooldown_seconds: 0,
    priority: 10,
  },
  {
    platform: 'tiktok_live',
    event_type: 'subscription',
    event_key: 'default',
    event_name: 'New subscriber',
    animation: 'Happy dance',
    line: 'Welcome to the crew!',
    cooldown_seconds: 10,
    priority: 5,
  },
  {
    platform: 'tiktok_live',
    event_type: 'paid_subscription',
    event_key: 'paid_sub',
    event_name: 'Paid subscription',
    animation: 'Spin jump',
    line: 'Paid sub squad — welcome to the inner circle!',
    cooldown_seconds: 15,
    priority: 8,
  },
  {
    platform: 'youtube',
    event_type: 'gift',
    event_key: 'super_thanks',
    event_name: 'Super Thanks',
    animation: 'Spin jump',
    line: 'Thanks for the boost!',
    cooldown_seconds: 0,
    priority: 10,
  },
  {
    platform: 'youtube',
    event_type: 'subscription',
    event_key: 'default',
    event_name: 'New subscriber',
    animation: null,
    line: 'Welcome to the channel — glad to have you here!',
    cooldown_seconds: 0,
    priority: 4,
  },
  {
    platform: 'youtube',
    event_type: 'paid_subscription',
    event_key: 'tier_1',
    event_name: 'Membership Tier 1',
    animation: 'Happy dance',
    line: 'Tier 1 squad, let us go!',
    cooldown_seconds: 15,
    priority: 8,
  },
];
for (const spec of triggerSpecs) {
  await ensure(
    '/api/v1/users/me/live-triggers',
    triggers,
    (trigger) =>
      trigger.character_id === bolt.id &&
      trigger.platform === spec.platform &&
      trigger.event_type === spec.event_type &&
      trigger.event_key === spec.event_key,
    {
      character_id: bolt.id,
      platform: spec.platform,
      event_type: spec.event_type,
      event_key: spec.event_key,
      event_name: spec.event_name,
      animation_id: spec.animation
        ? animationByName.get(spec.animation).id
        : null,
      line: spec.line,
      cooldown_seconds: spec.cooldown_seconds,
      priority: spec.priority,
      is_enabled: true,
    },
    `trigger ${spec.platform}/${spec.event_type}/${spec.event_key}`,
  );
}

const sessions = await request('/api/v1/users/me/stream-sessions');
const session = await ensure(
  '/api/v1/users/me/stream-sessions',
  sessions,
  (item) => item.title === 'Friday night hangout',
  {
    channel_id: tiktokChannel.id,
    overlay_id: overlay.id,
    character_id: bolt.id,
    platform: 'tiktok_live',
    status: 'ended',
    external_stream_id: 'demo_prev_101',
    title: 'Friday night hangout',
    started_at: '2026-12-28T18:00:00.000Z',
    ended_at: '2026-12-28T19:12:00.000Z',
  },
  'ended stream session',
);

const user = await request('/api/v1/users/me');
const wallet = await request('/api/v1/users/me/wallet');

console.log(
  JSON.stringify(
    {
      api_url: apiUrl,
      user: { id: user.id, first_name: user.first_name },
      wallet: { id: wallet.id, balance: wallet.balance },
      created,
      reused,
      ids: {
        character: bolt.id,
        overlay: overlay.id,
        overlay_token: overlay.token,
        channel: tiktokChannel.id,
        session: session.id,
      },
      ...describeCookieJar(cookieJar),
    },
    null,
    2,
  ),
);
