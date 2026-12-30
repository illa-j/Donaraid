import { cx } from '@/shared/lib/cx';
import type {
  GenerationStatus,
  LiveEventStatus,
  LiveEventType,
  LivePlatform,
  PaymentStatus,
  StreamStatus,
  TransactionType,
} from '../_lib/types';

type BadgeTone = 'neutral' | 'active' | 'success' | 'danger' | 'warning';

const TONE_CLASS: Record<BadgeTone, string> = {
  neutral: 'dash-badge--neutral',
  active: 'dash-badge--active',
  success: 'dash-badge--success',
  danger: 'dash-badge--danger',
  warning: 'dash-badge--warning',
};

const GENERATION_TONE: Record<GenerationStatus, BadgeTone> = {
  pending: 'warning',
  queued: 'active',
  processing: 'active',
  completed: 'success',
  failed: 'danger',
  cancelled: 'neutral',
  timed_out: 'danger',
};

const GENERATION_LABEL: Record<GenerationStatus, string> = {
  pending: 'Pending',
  queued: 'Queued',
  processing: 'Processing',
  completed: 'Completed',
  failed: 'Failed',
  cancelled: 'Cancelled',
  timed_out: 'Timed out',
};

const PAYMENT_TONE: Record<PaymentStatus, BadgeTone> = {
  pending: 'warning',
  completed: 'success',
  failed: 'danger',
  refunded: 'neutral',
  cancelled: 'neutral',
};

const TRANSACTION_TONE: Record<TransactionType, BadgeTone> = {
  top_up: 'success',
  spend: 'danger',
  refund: 'warning',
  bonus: 'success',
  adjustment: 'neutral',
};

const TRANSACTION_LABEL: Record<TransactionType, string> = {
  top_up: 'Top-up',
  spend: 'Spend',
  refund: 'Refund',
  bonus: 'Bonus',
  adjustment: 'Adjustment',
};

function Badge({
  tone,
  children,
}: {
  readonly tone: BadgeTone;
  readonly children: string;
}) {
  return <span className={cx('dash-badge', TONE_CLASS[tone])}>{children}</span>;
}

export function GenerationStatusBadge({
  status,
}: {
  readonly status: GenerationStatus;
}) {
  return (
    <Badge tone={GENERATION_TONE[status]}>{GENERATION_LABEL[status]}</Badge>
  );
}

export function PaymentStatusBadge({
  status,
}: {
  readonly status: PaymentStatus;
}) {
  return <Badge tone={PAYMENT_TONE[status]}>{status}</Badge>;
}

export function TransactionTypeBadge({
  type,
}: {
  readonly type: TransactionType;
}) {
  return <Badge tone={TRANSACTION_TONE[type]}>{TRANSACTION_LABEL[type]}</Badge>;
}

const LIVE_EVENT_TONE: Record<LiveEventStatus, BadgeTone> = {
  received: 'warning',
  queued: 'active',
  played: 'success',
  ignored: 'neutral',
  failed: 'danger',
};

const LIVE_EVENT_LABEL: Record<LiveEventStatus, string> = {
  received: 'Received',
  queued: 'Queued',
  played: 'Played',
  ignored: 'Ignored',
  failed: 'Failed',
};

const EVENT_TYPE_TONE: Record<LiveEventType, BadgeTone> = {
  gift: 'warning',
  subscription: 'success',
  paid_subscription: 'active',
};

export function LiveEventStatusBadge({
  status,
}: {
  readonly status: LiveEventStatus;
}) {
  return (
    <Badge tone={LIVE_EVENT_TONE[status]}>{LIVE_EVENT_LABEL[status]}</Badge>
  );
}

const EVENT_TYPE_LABEL: Record<LiveEventType, string> = {
  gift: 'Gift',
  subscription: 'Subscription',
  paid_subscription: 'Paid subscription',
};

export function EventTypeBadge({
  eventType,
}: {
  readonly eventType: LiveEventType;
}) {
  return (
    <Badge tone={EVENT_TYPE_TONE[eventType]}>
      {EVENT_TYPE_LABEL[eventType]}
    </Badge>
  );
}

const STREAM_TONE: Record<StreamStatus, BadgeTone> = {
  scheduled: 'warning',
  live: 'danger',
  ended: 'neutral',
  failed: 'danger',
};

const STREAM_LABEL: Record<StreamStatus, string> = {
  scheduled: 'Scheduled',
  live: 'Live',
  ended: 'Ended',
  failed: 'Failed',
};

export function StreamStatusBadge({
  status,
}: {
  readonly status: StreamStatus;
}) {
  return <Badge tone={STREAM_TONE[status]}>{STREAM_LABEL[status]}</Badge>;
}

export function PlatformBadge({
  platform,
}: {
  readonly platform: LivePlatform;
}) {
  return (
    <Badge tone={platform === 'tiktok_live' ? 'active' : 'danger'}>
      {platform === 'tiktok_live' ? 'TikTok Live' : 'YouTube'}
    </Badge>
  );
}
