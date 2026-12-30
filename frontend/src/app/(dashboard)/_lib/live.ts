import {
  buildAbsoluteUrl,
  getSiteUrl,
  normalizeSiteUrl,
} from '@/shared/lib/site';
import type {
  LiveChannel,
  LiveEventType,
  LivePlatform,
  LiveTrigger,
} from './types';

export const PLATFORM_LABELS: Record<LivePlatform, string> = {
  tiktok_live: 'TikTok Live',
  youtube: 'YouTube',
};

export const PLATFORMS: readonly LivePlatform[] = ['tiktok_live', 'youtube'];

export const EVENT_TYPE_LABELS: Record<LiveEventType, string> = {
  gift: 'Gift',
  follow: 'Follow',
  paid_follow: 'Paid follow',
};

export const EVENT_TYPES: readonly LiveEventType[] = [
  'gift',
  'follow',
  'paid_follow',
];

export interface EventPreset {
  readonly key: string;
  readonly name: string;
  readonly eventType: LiveEventType;
  readonly quantity?: number;
  readonly coinValue?: number;
  readonly amount?: number;
  readonly currency?: string;
}

/** Demo presets mirroring the backend mapping examples. */
export const EVENT_PRESETS: Record<LivePlatform, readonly EventPreset[]> = {
  tiktok_live: [
    {
      key: 'rose',
      name: 'Rose',
      eventType: 'gift',
      quantity: 1,
      coinValue: 1,
    },
    {
      key: 'tiktok',
      name: 'TikTok',
      eventType: 'gift',
      quantity: 1,
      coinValue: 5,
    },
    {
      key: 'galaxy',
      name: 'Galaxy',
      eventType: 'gift',
      quantity: 1,
      coinValue: 1000,
    },
    {
      key: 'follow',
      name: 'New follower',
      eventType: 'follow',
    },
    {
      key: 'paid_follow',
      name: 'Paid follow',
      eventType: 'paid_follow',
    },
  ],
  youtube: [
    {
      key: 'super_thanks',
      name: 'Super Thanks',
      eventType: 'gift',
      amount: 5,
      currency: 'USD',
    },
    {
      key: 'super_chat',
      name: 'Super Chat',
      eventType: 'gift',
      amount: 10,
      currency: 'USD',
    },
    {
      key: 'follow',
      name: 'New subscriber',
      eventType: 'follow',
    },
    {
      key: 'tier_1',
      name: 'Paid follow Tier 1',
      eventType: 'paid_follow',
      amount: 4.99,
      currency: 'USD',
    },
    {
      key: 'tier_2',
      name: 'Paid follow Tier 2',
      eventType: 'paid_follow',
      amount: 9.99,
      currency: 'USD',
    },
  ],
};

export function eventKeyPlaceholder(
  platform: LivePlatform,
  eventType: LiveEventType,
): string {
  if (eventType === 'follow') return 'follow';
  if (eventType === 'paid_follow') {
    return platform === 'youtube' ? 'tier_1' : 'paid_follow';
  }
  return platform === 'youtube' ? 'super_thanks' : 'rose';
}

export function eventKeyHint(
  platform: LivePlatform,
  eventType: LiveEventType,
): string {
  if (eventType === 'follow') {
    return 'Event key sent by your ingest tool for a follow event, e.g. follow.';
  }
  if (eventType === 'paid_follow') {
    return platform === 'youtube'
      ? 'Paid follow tier id or name, e.g. tier_1.'
      : 'Paid follow id or name, e.g. paid_follow.';
  }
  return platform === 'youtube'
    ? 'YouTube Super Chat / Super Thanks id or name, e.g. super_thanks.'
    : 'TikTok gift id or name, e.g. rose.';
}

export function overlaySourceUrl(token: string, origin?: string): string {
  const base = origin ? normalizeSiteUrl(origin) : getSiteUrl();
  return buildAbsoluteUrl(base || getSiteUrl(), `/overlay/${token}`);
}

export function channelLabel(
  channel: Pick<LiveChannel, 'display_name' | 'handle' | 'external_channel_id'>,
): string {
  return (
    channel.display_name?.trim() ||
    channel.handle?.trim() ||
    channel.external_channel_id
  );
}

export function triggerSummary(trigger: LiveTrigger): string {
  const parts: string[] = [];
  if (trigger.animation_id) parts.push('animation');
  if (trigger.line) parts.push('line');
  return parts.length > 0 ? parts.join(' + ') : 'no action';
}
