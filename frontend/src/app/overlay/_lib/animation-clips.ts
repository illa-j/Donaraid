import type { BoltClipId } from '@/app/(marketing)/_components/three/bolt-types';
import type { Animation } from '../../(dashboard)/_lib/types';

export interface OverlayAnimationClip {
  readonly id: BoltClipId;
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

export function animationClipLabel(clip: BoltClipId): string {
  return CLIP_LABELS[clip];
}

// Order matters: more specific motions win over generic ones
// ("Spin jump" → spin_jump before "360 spin"/"walk", "Wave hello" → wave before talk).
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
 * Maps a generated/seed animation record to the 3D clip played by the bundled
 * model. The demo model has 15 baked clips; names/prompts are matched by
 * keywords, with a friendly fallback so every animation visibly performs.
 */
export function resolveAnimationClip(
  animation: Pick<Animation, 'name' | 'description'> | null | undefined,
): BoltClipId | null {
  if (!animation) return null;
  const haystack =
    `${animation.name} ${animation.description ?? ''}`.toLowerCase();
  for (const rule of CLIP_RULES) {
    if (rule.pattern.test(haystack)) return rule.clip;
  }
  return 'cheer';
}
