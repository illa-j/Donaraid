import type { IconName } from '../ui/pixel-icons';
import type { BoltClipId } from '../three/bolt-types';

export const BOLT_CLIP_LABELS: Record<BoltClipId, string> = {
  idle: 'IDLE FLOAT',
  wave: 'WAVE HELLO',
  kiss: 'BLOW A KISS',
  dance: 'HAPPY DANCE',
  riff: 'RIFF SOLO',
  blast: 'BLAST-OFF',
  royal: 'ROYAL MODE',
  moonwalk: 'MOONWALK',
  walk: 'CHEERFUL WALK',
  spin_jump: 'SPIN JUMP',
  talk: 'TALK',
  cheer: 'CHEER',
  shrug: 'SHRUG',
  bow: 'THANK YOU',
  turntable: '360 SPIN',
};

export interface BoltGiftAction {
  readonly clip: BoltClipId;
  readonly icon: IconName;
  readonly label: string;
  readonly aria: string;
}

/** The five gift-triggered animations shown as icon buttons on Bolt's card. */
export const BOLT_GIFT_ACTIONS: readonly BoltGiftAction[] = [
  { clip: 'kiss', icon: 'rose', label: 'KISS', aria: 'Blow a kiss' },
  { clip: 'dance', icon: 'lollipop', label: 'DANCE', aria: 'Happy dance' },
  { clip: 'riff', icon: 'guitar', label: 'RIFF', aria: 'Air guitar riff' },
  { clip: 'blast', icon: 'rocket', label: 'BLAST', aria: 'Rocket blast-off' },
  { clip: 'royal', icon: 'crown', label: 'ROYAL', aria: 'Royal mode' },
] as const;

export interface BoltExtraAction {
  readonly clip: BoltClipId;
  readonly label: string;
  readonly aria: string;
}

/** Bolt's extra card actions (the `walk` clip drives the bottom companion). */
export const BOLT_EXTRA_ACTIONS: readonly BoltExtraAction[] = [
  { clip: 'wave', label: 'WAVE', aria: 'Wave hello' },
  { clip: 'talk', label: 'TALK', aria: 'Talk and gesture' },
  { clip: 'cheer', label: 'CHEER', aria: 'Cheer and laugh' },
  { clip: 'shrug', label: 'SHRUG', aria: 'Shrug' },
  { clip: 'bow', label: 'BOW', aria: 'Bow politely' },
  { clip: 'spin_jump', label: 'SPIN JUMP', aria: 'Jump and spin' },
  { clip: 'moonwalk', label: 'MOONWALK', aria: 'Moonwalk' },
  { clip: 'turntable', label: '360 SPIN', aria: 'Slow turntable spin' },
] as const;

/** Click reactions for the 3D Bolt figures in the hero and final CTA. */
export const HERO_CLICK_CLIPS: readonly BoltClipId[] = [
  'wave',
  'cheer',
  'kiss',
  'spin_jump',
] as const;

export const CTA_CLICK_CLIPS: readonly BoltClipId[] = [
  'wave',
  'cheer',
  'bow',
] as const;

export interface CharacterPipelineStep {
  readonly number: string;
  readonly tag: string;
  readonly icon: IconName;
  readonly tint: string;
  readonly title: string;
  readonly description: string;
  readonly chips?: readonly string[];
  readonly aiChip?: string;
}

export const CHARACTER_PIPELINE: readonly CharacterPipelineStep[] = [
  {
    number: '01',
    tag: 'NANO BANANA',
    icon: 'image',
    tint: '#dbeafe',
    title: 'Generate the look',
    description:
      'Describe your character in a sentence. The Nano Banana model generates its photo — any style, any vibe, straight from your idea.',
  },
  {
    number: '02',
    tag: 'IMAGE TO 3D',
    icon: 'cube',
    tint: '#ccfbf1',
    title: 'Turn the photo into 3D',
    description:
      'That image becomes a 3D model that can move, turn and react on stream. No sculpting, no 3D software.',
  },
  {
    number: '03',
    tag: 'AI ANIMATION',
    icon: 'spark',
    tint: '#ede9fe',
    title: 'Animate every gift',
    description:
      'Attach a ready-made move from the library, or describe a new one and let an AI model animate your character for that gift.',
    chips: ['WAVE', 'DANCE', 'RIFF SOLO'],
    aiChip: 'AI: "MOONWALK"',
  },
] as const;
