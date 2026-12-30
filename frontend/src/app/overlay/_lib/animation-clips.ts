import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import type { Animation } from '../../(dashboard)/_lib/types';

export interface OverlayAnimationClip {
  readonly id: string;
  readonly label: string;
}

const CLIP_LABELS: Record<BoltClipId, string> = {
  idle: 'Idle',
  wave: 'Wave',
  kiss: 'Blow a kiss',
  dance: 'Dance',
  riff: 'Riff',
  blast: 'Blast off',
  royal: 'Royal mode',
  moonwalk: 'Moonwalk',
  walk: 'Walk',
  spin_jump: 'Spin jump',
  talk: 'Talk',
  cheer: 'Cheer',
  shrug: 'Shrug',
  bow: 'Bow',
  turntable: '360 spin',
};

export const OVERLAY_ANIMATION_CLIPS: readonly OverlayAnimationClip[] = (
  [
    'wave',
    'dance',
    'spin_jump',
    'kiss',
    'riff',
    'blast',
    'royal',
    'moonwalk',
    'walk',
    'talk',
    'cheer',
    'shrug',
    'bow',
    'turntable',
  ] as const
).map((id) => ({ id, label: CLIP_LABELS[id] }));

export function isBoltClipId(value: unknown): value is BoltClipId {
  return (
    typeof value === 'string' &&
    Object.prototype.hasOwnProperty.call(CLIP_LABELS, value)
  );
}

export function isClipName(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

export function animationClipLabel(clip: string): string {
  if (Object.prototype.hasOwnProperty.call(CLIP_LABELS, clip)) {
    return CLIP_LABELS[clip as BoltClipId]!;
  }
  const humanized = clip
    .split(/[_-]+/)
    .filter(Boolean)
    .map((part, index) =>
      index === 0 ? `${part.charAt(0).toUpperCase()}${part.slice(1)}` : part,
    )
    .join(' ');
  return humanized || clip;
}

// Legacy fallback for old Bolt animation records that have no clip_name yet.
const CLIP_RULES: readonly {
  readonly pattern: RegExp;
  readonly clip: BoltClipId;
}[] = [
  { pattern: /moonwalk/, clip: 'moonwalk' },
  {
    pattern: /spin[\s-]*jump|jump[\s-]*(?:and|&)?[\s-]*spin|backflip|\bflip\b/,
    clip: 'spin_jump',
  },
  { pattern: /360|turntable|turn[\s-]*around|\btwirl\b/, clip: 'turntable' },
  { pattern: /danc|groove|disco|party/, clip: 'dance' },
  { pattern: /\bkiss\b|blow[\s-]*a[\s-]*kiss/, clip: 'kiss' },
  { pattern: /\briff\b|guitar|\brock\b/, clip: 'riff' },
  { pattern: /blast|rocket|launch|lift[\s-]*off|take[\s-]*off/, clip: 'blast' },
  { pattern: /royal|\bcrown\b|\bking\b|\bqueen\b/, clip: 'royal' },
  { pattern: /\bwalk\b|stroll/, clip: 'walk' },
  { pattern: /shrug/, clip: 'shrug' },
  { pattern: /\bbow\b|thank|polite/, clip: 'bow' },
  { pattern: /wave|waving/, clip: 'wave' },
  { pattern: /\btalk\b|speak|gesture|say\b/, clip: 'talk' },
  { pattern: /cheer|celebrat|happy|\bjoy\b|yay|laugh/, clip: 'cheer' },
];

/**
 * Prefer the explicit clip_name generated with the animation. Keyword mapping
 * stays only as a legacy fallback for old Bolt records without clip_name.
 */
export function resolveAnimationClip(
  animation:
    | (Pick<Animation, 'name' | 'description'> & {
        readonly clip_name?: string | null;
      })
    | null
    | undefined,
): string | null {
  if (!animation) return null;
  const explicit = animation.clip_name?.trim();
  if (explicit) return explicit;
  const haystack =
    `${animation.name} ${animation.description ?? ''}`.toLowerCase();
  for (const rule of CLIP_RULES) {
    if (rule.pattern.test(haystack)) return rule.clip;
  }
  return 'cheer';
}
