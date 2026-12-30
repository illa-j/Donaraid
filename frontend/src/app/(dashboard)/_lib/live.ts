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
  StreamStatus,
} from './types';

export const PLATFORM_LABELS: Record<LivePlatform, string> = {
  tiktok_live: 'TikTok Live',
  youtube: 'YouTube',
};

export const PLATFORMS: readonly LivePlatform[] = ['tiktok_live', 'youtube'];

export const EVENT_TYPE_LABELS: Record<LiveEventType, string> = {
  gift: 'Gift',
  subscription: 'Subscription',
  paid_subscription: 'Paid subscription',
};

export const EVENT_TYPES: readonly LiveEventType[] = [
  'gift',
  'subscription',
  'paid_subscription',
];

export const STREAM_STATUS_LABELS: Record<StreamStatus, string> = {
  scheduled: 'Scheduled',
  live: 'Live',
  ended: 'Ended',
  failed: 'Failed',
};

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
      key: 'default',
      name: 'New follower',
      eventType: 'subscription',
    },
    {
      key: 'paid_sub',
      name: 'Paid subscription',
      eventType: 'paid_subscription',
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
      key: 'default',
      name: 'New subscriber',
      eventType: 'subscription',
    },
    {
      key: 'tier_1',
      name: 'Membership Tier 1',
      eventType: 'paid_subscription',
      amount: 4.99,
      currency: 'USD',
    },
    {
      key: 'tier_2',
      name: 'Membership Tier 2',
      eventType: 'paid_subscription',
      amount: 9.99,
      currency: 'USD',
    },
  ],
};

export function eventKeyPlaceholder(
  platform: LivePlatform,
  eventType: LiveEventType,
): string {
  if (eventType === 'subscription') return 'default';
  if (eventType === 'paid_subscription') {
    return platform === 'youtube' ? 'tier_1' : 'sub_plan_id';
  }
  return platform === 'youtube' ? 'super_thanks' : 'rose';
}

export function eventKeyHint(
  platform: LivePlatform,
  eventType: LiveEventType,
): string {
  if (eventType === 'subscription') {
    return 'Use "default" for new followers / subscribers unless you need separate rules.';
  }
  if (eventType === 'paid_subscription') {
    return platform === 'youtube'
      ? 'YouTube membership tier id or name, e.g. tier_1.'
      : 'TikTok paid subscription plan id or name.';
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

export function formatSessionLength(
  startedAt: string | null,
  endedAt: string | null,
): string {
  if (!startedAt || !endedAt) return '—';
  const start = Date.parse(startedAt);
  const end = Date.parse(endedAt);
  if (!Number.isFinite(start) || !Number.isFinite(end) || end < start) {
    return '—';
  }
  const totalSeconds = Math.round((end - start) / 1000);
  if (totalSeconds < 60) return `${totalSeconds}s`;
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  if (minutes < 60) return `${minutes}m ${seconds}s`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ${minutes % 60}m`;
}

export function triggerSummary(trigger: LiveTrigger): string {
  const parts: string[] = [];
  if (trigger.animation_id) parts.push('animation');
  if (trigger.line) parts.push('line');
  return parts.length > 0 ? parts.join(' + ') : 'no action';
}
