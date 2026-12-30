import type { CSSProperties } from 'react';

/**
 * Overlay scene configuration lives entirely in the browser for now (no
 * backend coupling). The shape is intentionally open: colours, gradients,
 * uploaded/remote images, ambient and event effects, layout and custom CSS.
 */

export type OverlayEventType = 'gift' | 'subscription' | 'paid_subscription';

export type OverlayBackgroundMode =
  'transparent' | 'preset' | 'solid' | 'gradient' | 'image' | 'video';

export interface OverlayBackgroundSettings {
  mode: OverlayBackgroundMode;
  presetId: string;
  color: string;
  gradientFrom: string;
  gradientTo: string;
  gradientAngle: number;
  imageUrl: string;
  imageFit: 'cover' | 'contain';
  /** https:// video URL or local idb://<media id> reference. */
  videoUrl: string;
  videoFit: 'cover' | 'contain';
  videoLoop: boolean;
  /** 0..20 — scaled relative to the scene size. */
  blur: number;
  /** 0..70 — darkening overlay percentage. */
  dim: number;
}

export type AmbientEffectId =
  | 'sparkles'
  | 'stars'
  | 'bokeh'
  | 'confetti-rain'
  | 'fireflies'
  | 'snow'
  | 'hearts'
  | 'bubbles'
  | 'matrix'
  | 'scanlines'
  | 'light-rays'
  | 'glow-pulse';

export type EventEffectId =
  | 'none'
  | 'confetti'
  | 'hearts'
  | 'sparks'
  | 'flash'
  | 'shake'
  | 'ring'
  | 'spotlight';

export type EffectIntensity = 'low' | 'medium' | 'high';

export type ReactionMode = 'single' | 'cycle' | 'shuffle';

export interface OverlayReaction {
  /** single = first effect only, cycle = rotate in order, shuffle = random no-repeat. */
  mode: ReactionMode;
  /** Empty list means no visual reaction. */
  effects: EventEffectId[];
}

export interface OverlayEffectsSettings {
  ambient: AmbientEffectId[];
  intensity: EffectIntensity;
  accent: string;
  /** Default reaction playlist per event type. */
  eventReactions: Record<OverlayEventType, OverlayReaction>;
  /** Per-trigger overrides keyed by trigger id; missing = inherit the type default. */
  triggerReactions: Record<string, OverlayReaction>;
}

export const REACTION_MODE_OPTIONS: readonly {
  readonly id: ReactionMode;
  readonly label: string;
}[] = [
  { id: 'cycle', label: 'Cycle in order' },
  { id: 'shuffle', label: 'Shuffle (no repeat)' },
];

export interface OverlayLayoutSettings {
  showCharacter: boolean;
  showBubble: boolean;
  /** 0.6..1.5 */
  characterScale: number;
  /** 0.8..1.4 */
  bubbleScale: number;
  /** Scene units (-25..25), positive = right. */
  characterX: number;
  /** Scene units (-15..25), positive = down. */
  characterY: number;
  bubblePosition: 'above' | 'below';
}

export interface OverlaySettings {
  version: 1;
  background: OverlayBackgroundSettings;
  effects: OverlayEffectsSettings;
  layout: OverlayLayoutSettings;
  customCss: string;
}

export interface BackgroundPreset {
  readonly id: string;
  readonly label: string;
  readonly description: string;
  readonly style: CSSProperties;
  readonly className?: string;
}

const DRIFT_CLASS = 'obs-bg--drift';

export const BACKGROUND_PRESETS: readonly BackgroundPreset[] = [
  {
    id: 'midnight',
    label: 'Midnight',
    description: 'Deep navy with cool blue and violet glows',
    style: {
      backgroundColor: '#080e1e',
      backgroundImage:
        'radial-gradient(circle at 18% 12%, rgba(56,189,248,0.32), transparent 44%), radial-gradient(circle at 84% 18%, rgba(168,85,247,0.34), transparent 46%), radial-gradient(circle at 50% 105%, rgba(59,130,246,0.28), transparent 56%), linear-gradient(160deg, #070b18 0%, #101a33 55%, #0b1324 100%)',
    },
  },
  {
    id: 'neon-grid',
    label: 'Neon grid',
    description: 'Synthwave grid with mint and rose horizon glow',
    style: {
      backgroundColor: '#060b18',
      backgroundImage:
        'radial-gradient(ellipse at 50% 0%, rgba(62,242,200,0.24), transparent 55%), radial-gradient(ellipse at 50% 106%, rgba(255,77,125,0.34), transparent 56%), linear-gradient(rgba(62,242,200,0.16) 1px, transparent 1px), linear-gradient(90deg, rgba(62,242,200,0.16) 1px, transparent 1px), linear-gradient(180deg, #060b18 0%, #0d1730 62%, #1c0f30 100%)',
      backgroundSize: 'auto, auto, 40px 40px, 40px 40px, auto',
      backgroundPosition: 'center, center, center, center, center',
    },
  },
  {
    id: 'aurora',
    label: 'Aurora',
    description: 'Slow drifting northern lights over a dark sky',
    className: DRIFT_CLASS,
    style: {
      backgroundColor: '#05101a',
      backgroundImage:
        'radial-gradient(ellipse at 20% 20%, rgba(62,242,200,0.55), transparent 50%), radial-gradient(ellipse at 78% 28%, rgba(96,165,250,0.5), transparent 52%), radial-gradient(ellipse at 52% 88%, rgba(168,85,247,0.42), transparent 56%), linear-gradient(165deg, #04101b 0%, #0a1a2b 60%, #110d25 100%)',
      backgroundSize: '160% 160%, 150% 150%, 160% 160%, auto',
      backgroundPosition: '0% 50%, 100% 40%, 50% 100%, center',
    },
  },
  {
    id: 'sunset',
    label: 'Sunset',
    description: 'Warm orange-to-violet evening gradient',
    style: {
      backgroundColor: '#2a0f2c',
      backgroundImage:
        'radial-gradient(circle at 50% 78%, rgba(255,210,63,0.5), transparent 42%), radial-gradient(circle at 18% 20%, rgba(255,77,125,0.38), transparent 50%), linear-gradient(165deg, #33104a 0%, #8b1e54 45%, #ff6a3d 82%, #ffb347 100%)',
    },
  },
  {
    id: 'cyberpunk',
    label: 'Cyberpunk',
    description: 'Magenta and cyan city-night glare',
    className: DRIFT_CLASS,
    style: {
      backgroundColor: '#070712',
      backgroundImage:
        'radial-gradient(circle at 12% 25%, rgba(255,77,125,0.42), transparent 45%), radial-gradient(circle at 88% 70%, rgba(34,211,238,0.42), transparent 48%), repeating-linear-gradient(135deg, rgba(255,255,255,0.035) 0 2px, transparent 2px 18px), linear-gradient(160deg, #06060f 0%, #150b28 55%, #07182a 100%)',
      backgroundSize: '150% 150%, 150% 150%, auto, auto',
      backgroundPosition: '0% 0%, 100% 100%, center, center',
    },
  },
  {
    id: 'candy',
    label: 'Candy pop',
    description: 'Playful pastel pink, cyan and lemon blobs',
    style: {
      backgroundColor: '#fff1f7',
      backgroundImage:
        'radial-gradient(circle at 18% 18%, rgba(255,77,125,0.38), transparent 48%), radial-gradient(circle at 82% 22%, rgba(96,165,250,0.36), transparent 48%), radial-gradient(circle at 50% 95%, rgba(255,210,63,0.45), transparent 52%), linear-gradient(150deg, #fff5fb 0%, #e8f4ff 100%)',
    },
  },
  {
    id: 'mint-studio',
    label: 'Mint studio',
    description: 'Light mint studio wall with a soft spotlight',
    style: {
      backgroundColor: '#effffb',
      backgroundImage:
        'radial-gradient(circle at 50% 22%, rgba(255,255,255,0.95), transparent 46%), radial-gradient(circle at 16% 85%, rgba(62,242,200,0.36), transparent 50%), linear-gradient(165deg, #f2fffb 0%, #d7f7ef 100%)',
    },
  },
  {
    id: 'warm-studio',
    label: 'Warm studio',
    description: 'Cozy cream backdrop with a warm key light',
    style: {
      backgroundColor: '#fbf1e2',
      backgroundImage:
        'radial-gradient(circle at 50% 18%, rgba(255,255,255,0.95), transparent 44%), radial-gradient(circle at 84% 82%, rgba(255,180,90,0.42), transparent 54%), linear-gradient(160deg, #fff7ec 0%, #f1dcc2 100%)',
    },
  },
  {
    id: 'ocean',
    label: 'Deep ocean',
    description: 'Cool blue depths with teal light rays',
    style: {
      backgroundColor: '#031625',
      backgroundImage:
        'radial-gradient(ellipse at 50% 0%, rgba(125,211,252,0.4), transparent 55%), radial-gradient(circle at 15% 78%, rgba(62,242,200,0.24), transparent 50%), linear-gradient(180deg, #06263d 0%, #041426 55%, #020a14 100%)',
    },
  },
  {
    id: 'forest',
    label: 'Enchanted forest',
    description: 'Deep emerald glade with glowing mist',
    style: {
      backgroundColor: '#04140f',
      backgroundImage:
        'radial-gradient(circle at 24% 28%, rgba(62,242,200,0.3), transparent 48%), radial-gradient(circle at 80% 20%, rgba(163,230,53,0.22), transparent 42%), radial-gradient(circle at 50% 105%, rgba(16,185,129,0.32), transparent 55%), linear-gradient(165deg, #04130f 0%, #0a261c 60%, #061410 100%)',
    },
  },
  {
    id: 'lava',
    label: 'Lava core',
    description: 'Molten orange glow over charcoal darkness',
    style: {
      backgroundColor: '#120404',
      backgroundImage:
        'radial-gradient(ellipse at 50% 112%, rgba(255,120,40,0.65), transparent 58%), radial-gradient(circle at 20% 30%, rgba(220,38,38,0.34), transparent 48%), radial-gradient(circle at 82% 42%, rgba(251,146,60,0.28), transparent 44%), linear-gradient(180deg, #120404 0%, #230707 60%, #3b0c05 100%)',
    },
  },
  {
    id: 'arcade',
    label: 'Pixel arcade',
    description: 'Purple arcade cabinet with dotted neon lights',
    style: {
      backgroundColor: '#100622',
      backgroundImage:
        'radial-gradient(circle at 50% 0%, rgba(255,77,125,0.34), transparent 52%), radial-gradient(rgba(255,255,255,0.16) 1.5px, transparent 1.5px), linear-gradient(160deg, #120726 0%, #241048 60%, #10061e 100%)',
      backgroundSize: 'auto, 26px 26px, auto',
      backgroundPosition: 'center, center, center',
    },
  },
  {
    id: 'blueprint',
    label: 'Blueprint',
    description: 'Technical grid on deep blueprint blue',
    style: {
      backgroundColor: '#061b35',
      backgroundImage:
        'radial-gradient(circle at 50% 30%, rgba(96,165,250,0.28), transparent 55%), linear-gradient(rgba(147,197,253,0.14) 1px, transparent 1px), linear-gradient(90deg, rgba(147,197,253,0.14) 1px, transparent 1px), linear-gradient(180deg, #071d38 0%, #041226 100%)',
      backgroundSize: 'auto, 32px 32px, 32px 32px, auto',
      backgroundPosition: 'center, center, center, center',
    },
  },
  {
    id: 'paper',
    label: 'Paper grid',
    description: 'Bright graph paper for a clean light scene',
    style: {
      backgroundColor: '#fffdf7',
      backgroundImage:
        'radial-gradient(circle at 50% 20%, rgba(255,255,255,0.9), transparent 55%), linear-gradient(rgba(11,19,36,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(11,19,36,0.07) 1px, transparent 1px), linear-gradient(160deg, #fffdf8 0%, #f2efe4 100%)',
      backgroundSize: 'auto, 28px 28px, 28px 28px, auto',
      backgroundPosition: 'center, center, center, center',
    },
  },
  {
    id: 'frost',
    label: 'Frost',
    description: 'Icy winter sky with cool blue shimmer',
    style: {
      backgroundColor: '#eaf6ff',
      backgroundImage:
        'radial-gradient(circle at 20% 20%, rgba(255,255,255,0.95), transparent 44%), radial-gradient(circle at 82% 70%, rgba(125,211,252,0.42), transparent 54%), linear-gradient(165deg, #f7fbff 0%, #cde9fb 55%, #b8d9f5 100%)',
    },
  },
];

export const AMBIENT_EFFECTS: readonly {
  readonly id: AmbientEffectId;
  readonly label: string;
  readonly kind: 'canvas' | 'css';
  readonly description: string;
}[] = [
  {
    id: 'sparkles',
    label: 'Sparkles',
    kind: 'canvas',
    description: 'Twinkling stars',
  },
  {
    id: 'stars',
    label: 'Starfield',
    kind: 'canvas',
    description: 'Soft drifting stars',
  },
  {
    id: 'bokeh',
    label: 'Bokeh',
    kind: 'canvas',
    description: 'Floating light orbs',
  },
  {
    id: 'confetti-rain',
    label: 'Confetti rain',
    kind: 'canvas',
    description: 'Gentle falling confetti',
  },
  {
    id: 'fireflies',
    label: 'Fireflies',
    kind: 'canvas',
    description: 'Warm glowing fireflies',
  },
  {
    id: 'snow',
    label: 'Snow',
    kind: 'canvas',
    description: 'Falling snowflakes',
  },
  {
    id: 'hearts',
    label: 'Floating hearts',
    kind: 'canvas',
    description: 'Rising hearts',
  },
  {
    id: 'bubbles',
    label: 'Bubbles',
    kind: 'canvas',
    description: 'Drifting soap bubbles',
  },
  {
    id: 'matrix',
    label: 'Matrix rain',
    kind: 'canvas',
    description: 'Digital rain columns',
  },
  {
    id: 'scanlines',
    label: 'Scanlines',
    kind: 'css',
    description: 'Retro CRT lines',
  },
  {
    id: 'light-rays',
    label: 'Light rays',
    kind: 'css',
    description: 'Slow rotating beams',
  },
  {
    id: 'glow-pulse',
    label: 'Glow pulse',
    kind: 'css',
    description: 'Pulsing edge glow',
  },
];

export const EVENT_EFFECT_OPTIONS: readonly {
  readonly id: EventEffectId;
  readonly label: string;
}[] = [
  { id: 'none', label: 'None' },
  { id: 'confetti', label: 'Confetti burst' },
  { id: 'hearts', label: 'Rising hearts' },
  { id: 'sparks', label: 'Spark burst' },
  { id: 'flash', label: 'Screen flash' },
  { id: 'shake', label: 'Screen shake' },
  { id: 'ring', label: 'Shockwave rings' },
  { id: 'spotlight', label: 'Spotlight' },
];

export const EVENT_TYPE_LABELS: Record<OverlayEventType, string> = {
  gift: 'Gift',
  subscription: 'Subscription',
  paid_subscription: 'Paid subscription',
};

export const ACCENT_SWATCHES: readonly string[] = [
  '#3ef2c8',
  '#ffd23f',
  '#ff4d7d',
  '#22d3ee',
  '#a78bfa',
  '#fb923c',
  '#f8fafc',
];

export const OVERLAY_EVENT_TYPES: readonly OverlayEventType[] = [
  'gift',
  'subscription',
  'paid_subscription',
];

export const DEFAULT_ACCENT = '#3ef2c8';

export function createDefaultBackground(): OverlayBackgroundSettings {
  return {
    mode: 'transparent',
    presetId: 'neon-grid',
    color: '#0b1324',
    gradientFrom: '#0b1324',
    gradientTo: '#3ef2c8',
    gradientAngle: 135,
    imageUrl: '',
    imageFit: 'cover',
    videoUrl: '',
    videoFit: 'cover',
    videoLoop: true,
    blur: 0,
    dim: 0,
  };
}

export function singleReaction(effect: EventEffectId): OverlayReaction {
  return effect === 'none'
    ? { mode: 'single', effects: [] }
    : { mode: 'single', effects: [effect] };
}

export function cycleReaction(...effects: EventEffectId[]): OverlayReaction {
  const list = effects.filter((effect) => effect !== 'none');
  return {
    mode: list.length > 1 ? 'cycle' : 'single',
    effects: list,
  };
}

export function cloneReaction(reaction: OverlayReaction): OverlayReaction {
  return { mode: reaction.mode, effects: [...reaction.effects] };
}

const EFFECT_LABELS: Record<EventEffectId, string> =
  EVENT_EFFECT_OPTIONS.reduce(
    (accumulator, option) => {
      accumulator[option.id] = option.label;
      return accumulator;
    },
    {} as Record<EventEffectId, string>,
  );

export function reactionSummary(reaction: OverlayReaction | undefined): string {
  if (!reaction || reaction.effects.length === 0) return 'No reaction';
  const names = reaction.effects.map((effect) => EFFECT_LABELS[effect]);
  if (reaction.effects.length === 1) return names[0]!;
  const modeLabel =
    reaction.mode === 'shuffle'
      ? 'Shuffle'
      : reaction.mode === 'cycle'
        ? 'Cycle'
        : 'Single';
  return `${reaction.effects.length} effects · ${modeLabel}: ${names.join(', ')}`;
}

function hashString(value: string): number {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

export function resolveReactionEffect(
  reaction: OverlayReaction | undefined,
  currentEventId: string,
  previousEventIds: readonly string[],
): EventEffectId {
  if (!reaction) return 'none';
  const effects = reaction.effects.filter((effect) => effect !== 'none');
  if (effects.length === 0) return 'none';
  if (reaction.mode === 'single' || effects.length === 1) return effects[0]!;
  if (reaction.mode === 'cycle') {
    return effects[previousEventIds.length % effects.length]!;
  }
  // Shuffle: deterministic per event id, replaying the playlist history so two
  // consecutive events never pick the same burst.
  let lastIndex = -1;
  for (const eventId of [...previousEventIds, currentEventId]) {
    let index = hashString(eventId) % effects.length;
    if (index === lastIndex) index = (index + 1) % effects.length;
    lastIndex = index;
  }
  return effects[Math.max(0, lastIndex)]!;
}

export function resolveEventReaction(
  effects: OverlayEffectsSettings,
  eventType: OverlayEventType,
  triggerId: string | null | undefined,
  currentEventId: string,
  previousEventIds: readonly string[],
): EventEffectId {
  const override = triggerId ? effects.triggerReactions[triggerId] : undefined;
  const reaction = override ?? effects.eventReactions[eventType];
  return resolveReactionEffect(reaction, currentEventId, previousEventIds);
}

export function createDefaultOverlaySettings(): OverlaySettings {
  return {
    version: 1,
    background: createDefaultBackground(),
    effects: {
      ambient: [],
      intensity: 'medium',
      accent: DEFAULT_ACCENT,
      eventReactions: {
        gift: { mode: 'single', effects: ['confetti'] },
        subscription: { mode: 'cycle', effects: ['sparks', 'hearts', 'ring'] },
        paid_subscription: { mode: 'cycle', effects: ['flash', 'spotlight'] },
      },
      triggerReactions: {},
    },
    layout: {
      showCharacter: true,
      showBubble: true,
      characterScale: 1,
      bubbleScale: 1,
      characterX: 0,
      characterY: 0,
      bubblePosition: 'above',
    },
    customCss: '',
  };
}

export interface SceneTheme {
  readonly id: string;
  readonly label: string;
  readonly description: string;
  readonly background: OverlayBackgroundSettings;
  readonly ambient: readonly AmbientEffectId[];
  readonly intensity: EffectIntensity;
  readonly accent: string;
  readonly eventReactions: Record<OverlayEventType, OverlayReaction>;
}

function presetBackground(
  presetId: string,
  extra: Partial<OverlayBackgroundSettings> = {},
): OverlayBackgroundSettings {
  return {
    ...createDefaultBackground(),
    mode: 'preset',
    presetId,
    ...extra,
  };
}

export const SCENE_THEMES: readonly SceneTheme[] = [
  {
    id: 'neon-night',
    label: 'Neon night',
    description: 'Grid stage with sparkles and confetti gifts',
    background: presetBackground('neon-grid'),
    ambient: ['sparkles'],
    intensity: 'medium',
    accent: '#3ef2c8',
    eventReactions: {
      gift: singleReaction('confetti'),
      subscription: cycleReaction('hearts', 'sparks', 'ring'),
      paid_subscription: cycleReaction('flash', 'spotlight', 'shake'),
    },
  },
  {
    id: 'transparent',
    label: 'Clean for OBS',
    description: 'Transparent background with snappy event bursts',
    background: createDefaultBackground(),
    ambient: [],
    intensity: 'medium',
    accent: '#3ef2c8',
    eventReactions: {
      gift: singleReaction('confetti'),
      subscription: cycleReaction('sparks', 'ring'),
      paid_subscription: cycleReaction('flash', 'shake'),
    },
  },
  {
    id: 'cozy-studio',
    label: 'Cozy studio',
    description: 'Warm studio light with bokeh and hearts',
    background: presetBackground('warm-studio'),
    ambient: ['bokeh', 'glow-pulse'],
    intensity: 'medium',
    accent: '#ffd23f',
    eventReactions: {
      gift: singleReaction('hearts'),
      subscription: cycleReaction('sparks', 'hearts', 'ring'),
      paid_subscription: cycleReaction('confetti', 'flash'),
    },
  },
  {
    id: 'cyber-night',
    label: 'Cyber night',
    description: 'Cyberpunk glare, scanlines and light beams',
    background: presetBackground('cyberpunk'),
    ambient: ['scanlines', 'light-rays'],
    intensity: 'high',
    accent: '#ff4d7d',
    eventReactions: {
      gift: singleReaction('sparks'),
      subscription: cycleReaction('confetti', 'sparks', 'ring'),
      paid_subscription: cycleReaction('shake', 'flash', 'ring'),
    },
  },
  {
    id: 'aurora-dream',
    label: 'Aurora dream',
    description: 'Drifting aurora, stars and soft bokeh',
    background: presetBackground('aurora'),
    ambient: ['stars', 'bokeh'],
    intensity: 'medium',
    accent: '#3ef2c8',
    eventReactions: {
      gift: singleReaction('sparks'),
      subscription: cycleReaction('hearts', 'ring', 'sparks'),
      paid_subscription: cycleReaction('flash', 'spotlight'),
    },
  },
  {
    id: 'sunset-chill',
    label: 'Sunset chill',
    description: 'Warm sunset with fireflies and spotlights',
    background: presetBackground('sunset'),
    ambient: ['fireflies', 'bokeh'],
    intensity: 'medium',
    accent: '#ffd23f',
    eventReactions: {
      gift: singleReaction('hearts'),
      subscription: cycleReaction('sparks', 'ring', 'hearts'),
      paid_subscription: cycleReaction('spotlight', 'flash'),
    },
  },
  {
    id: 'candy-pop',
    label: 'Candy pop',
    description: 'Pastel party with bubbles and confetti rain',
    background: presetBackground('candy'),
    ambient: ['bubbles', 'confetti-rain'],
    intensity: 'medium',
    accent: '#ff4d7d',
    eventReactions: {
      gift: singleReaction('confetti'),
      subscription: cycleReaction('hearts', 'sparks'),
      paid_subscription: cycleReaction('flash', 'confetti'),
    },
  },
  {
    id: 'pixel-arcade',
    label: 'Pixel arcade',
    description: 'Arcade dots, matrix rain and CRT scanlines',
    background: presetBackground('arcade'),
    ambient: ['matrix', 'scanlines'],
    intensity: 'medium',
    accent: '#3ef2c8',
    eventReactions: {
      gift: singleReaction('confetti'),
      subscription: cycleReaction('sparks', 'ring'),
      paid_subscription: cycleReaction('shake', 'flash'),
    },
  },
  {
    id: 'winter-frost',
    label: 'Winter frost',
    description: 'Icy backdrop with falling snow',
    background: presetBackground('frost'),
    ambient: ['snow'],
    intensity: 'medium',
    accent: '#7dd3fc',
    eventReactions: {
      gift: singleReaction('sparks'),
      subscription: cycleReaction('hearts', 'ring', 'sparks'),
      paid_subscription: cycleReaction('ring', 'flash'),
    },
  },
  {
    id: 'lava-stage',
    label: 'Lava stage',
    description: 'Molten glow with fireflies and heavy bursts',
    background: presetBackground('lava'),
    ambient: ['fireflies', 'bokeh'],
    intensity: 'high',
    accent: '#fb923c',
    eventReactions: {
      gift: singleReaction('sparks'),
      subscription: cycleReaction('hearts', 'sparks', 'ring'),
      paid_subscription: cycleReaction('ring', 'shake', 'flash'),
    },
  },
  {
    id: 'deep-ocean',
    label: 'Deep ocean',
    description: 'Calm blue depths with bubbles and drifting stars',
    background: presetBackground('ocean'),
    ambient: ['bubbles', 'stars'],
    intensity: 'low',
    accent: '#22d3ee',
    eventReactions: {
      gift: singleReaction('hearts'),
      subscription: cycleReaction('sparks', 'ring', 'hearts'),
      paid_subscription: cycleReaction('ring', 'spotlight'),
    },
  },
  {
    id: 'minimal-paper',
    label: 'Minimal paper',
    description: 'Clean light grid with subtle rings',
    background: presetBackground('paper'),
    ambient: [],
    intensity: 'low',
    accent: '#0b1324',
    eventReactions: {
      gift: singleReaction('confetti'),
      subscription: cycleReaction('sparks', 'ring'),
      paid_subscription: cycleReaction('ring', 'flash'),
    },
  },
];

export function applyTheme(
  settings: OverlaySettings,
  theme: SceneTheme,
): OverlaySettings {
  return {
    ...settings,
    background: { ...theme.background },
    effects: {
      ...settings.effects,
      ambient: [...theme.ambient],
      intensity: theme.intensity,
      accent: theme.accent,
      eventReactions: {
        gift: cloneReaction(theme.eventReactions.gift),
        subscription: cloneReaction(theme.eventReactions.subscription),
        paid_subscription: cloneReaction(
          theme.eventReactions.paid_subscription,
        ),
      },
      triggerReactions: {},
    },
  };
}

export function createSettingsFromTheme(themeId: string): OverlaySettings {
  const base = createDefaultOverlaySettings();
  const theme = SCENE_THEMES.find((item) => item.id === themeId);
  return theme ? applyTheme(base, theme) : base;
}

/* ----------------------------- normalisation ---------------------------- */

function asRecord(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object'
    ? (value as Record<string, unknown>)
    : {};
}

function clampNumber(
  value: unknown,
  min: number,
  max: number,
  fallback: number,
): number {
  return typeof value === 'number' && Number.isFinite(value)
    ? Math.min(max, Math.max(min, value))
    : fallback;
}

function isHexColor(value: unknown): value is string {
  return typeof value === 'string' && /^#[0-9a-f]{3,8}$/i.test(value);
}

function normalizeColor(value: unknown, fallback: string): string {
  return isHexColor(value) ? value : fallback;
}

function isSafeImageUrl(value: string): boolean {
  return /^(https:\/\/|data:image\/)/i.test(value);
}

export function normalizeOverlaySettings(raw: unknown): OverlaySettings {
  const defaults = createDefaultOverlaySettings();
  const root = asRecord(raw);
  const bgRaw = asRecord(root.background);
  const fxRaw = asRecord(root.effects);
  const layoutRaw = asRecord(root.layout);

  const modeValues: readonly OverlayBackgroundMode[] = [
    'transparent',
    'preset',
    'solid',
    'gradient',
    'image',
    'video',
  ];
  const mode = modeValues.includes(bgRaw.mode as OverlayBackgroundMode)
    ? (bgRaw.mode as OverlayBackgroundMode)
    : defaults.background.mode;
  const presetId =
    typeof bgRaw.presetId === 'string' &&
    BACKGROUND_PRESETS.some((preset) => preset.id === bgRaw.presetId)
      ? bgRaw.presetId
      : defaults.background.presetId;
  // Keep the raw value while the user is typing; unsafe URLs are simply
  // ignored when the background layer is rendered.
  const imageUrl =
    typeof bgRaw.imageUrl === 'string'
      ? bgRaw.imageUrl.trim().slice(0, 2048)
      : '';
  const imageFit = bgRaw.imageFit === 'contain' ? 'contain' : 'cover';
  const videoUrl =
    typeof bgRaw.videoUrl === 'string'
      ? bgRaw.videoUrl.trim().slice(0, 2048)
      : '';
  const videoFit = bgRaw.videoFit === 'contain' ? 'contain' : 'cover';
  const videoLoop =
    typeof bgRaw.videoLoop === 'boolean' ? bgRaw.videoLoop : true;

  const ambientIds = new Set(AMBIENT_EFFECTS.map((effect) => effect.id));
  const ambient = Array.isArray(fxRaw.ambient)
    ? Array.from(
        new Set(
          fxRaw.ambient.filter(
            (item): item is AmbientEffectId =>
              typeof item === 'string' &&
              ambientIds.has(item as AmbientEffectId),
          ),
        ),
      )
    : [];
  const intensityValues: readonly EffectIntensity[] = ['low', 'medium', 'high'];
  const intensity = intensityValues.includes(fxRaw.intensity as EffectIntensity)
    ? (fxRaw.intensity as EffectIntensity)
    : defaults.effects.intensity;
  const effectIds = new Set(EVENT_EFFECT_OPTIONS.map((option) => option.id));
  const normalizeReaction = (raw: unknown): OverlayReaction => {
    if (typeof raw === 'string') {
      return raw === 'none' || !effectIds.has(raw as EventEffectId)
        ? { mode: 'single', effects: [] }
        : { mode: 'single', effects: [raw as EventEffectId] };
    }
    const record = asRecord(raw);
    const rawEffects = Array.isArray(record.effects) ? record.effects : [];
    const list = Array.from(
      new Set(
        rawEffects.filter(
          (item): item is EventEffectId =>
            typeof item === 'string' &&
            item !== 'none' &&
            effectIds.has(item as EventEffectId),
        ),
      ),
    );
    if (list.length === 0) return { mode: 'single', effects: [] };
    if (list.length === 1) return { mode: 'single', effects: list };
    const mode: ReactionMode =
      record.mode === 'shuffle'
        ? 'shuffle'
        : record.mode === 'single'
          ? 'single'
          : 'cycle';
    return { mode, effects: list };
  };
  const hasReactionShape = (raw: unknown): boolean => {
    if (typeof raw === 'string') return true;
    const record = asRecord(raw);
    return (
      Array.isArray(record.effects) ||
      record.mode === 'single' ||
      record.mode === 'cycle' ||
      record.mode === 'shuffle'
    );
  };
  const eventReactionsRaw = asRecord(fxRaw.eventReactions);
  const legacyEventEffects = asRecord(fxRaw.eventEffects);
  const eventReactions = OVERLAY_EVENT_TYPES.reduce(
    (accumulator, eventType) => {
      const candidate = eventReactionsRaw[eventType];
      if (typeof candidate === 'string') {
        const valid =
          candidate === 'none' || effectIds.has(candidate as EventEffectId);
        accumulator[eventType] = valid
          ? normalizeReaction(candidate)
          : cloneReaction(defaults.effects.eventReactions[eventType]);
      } else if (hasReactionShape(candidate)) {
        accumulator[eventType] = normalizeReaction(candidate);
      } else if (typeof legacyEventEffects[eventType] === 'string') {
        const legacy = legacyEventEffects[eventType];
        const valid =
          legacy === 'none' || effectIds.has(legacy as EventEffectId);
        accumulator[eventType] = valid
          ? normalizeReaction(legacy)
          : cloneReaction(defaults.effects.eventReactions[eventType]);
      } else {
        accumulator[eventType] = cloneReaction(
          defaults.effects.eventReactions[eventType],
        );
      }
      return accumulator;
    },
    {} as Record<OverlayEventType, OverlayReaction>,
  );
  const triggerReactionsRaw = asRecord(fxRaw.triggerReactions);
  const triggerReactions: Record<string, OverlayReaction> = {};
  for (const [triggerId, value] of Object.entries(triggerReactionsRaw).slice(
    0,
    200,
  )) {
    const key = triggerId.trim();
    if (!key || !hasReactionShape(value)) continue;
    triggerReactions[key] = normalizeReaction(value);
  }

  return {
    version: 1,
    background: {
      mode,
      presetId,
      color: normalizeColor(bgRaw.color, defaults.background.color),
      gradientFrom: normalizeColor(
        bgRaw.gradientFrom,
        defaults.background.gradientFrom,
      ),
      gradientTo: normalizeColor(
        bgRaw.gradientTo,
        defaults.background.gradientTo,
      ),
      gradientAngle: clampNumber(
        bgRaw.gradientAngle,
        0,
        360,
        defaults.background.gradientAngle,
      ),
      imageUrl,
      imageFit,
      videoUrl,
      videoFit,
      videoLoop,
      blur: clampNumber(bgRaw.blur, 0, 20, defaults.background.blur),
      dim: clampNumber(bgRaw.dim, 0, 70, defaults.background.dim),
    },
    effects: {
      ambient,
      intensity,
      accent: normalizeColor(fxRaw.accent, defaults.effects.accent),
      eventReactions,
      triggerReactions,
    },
    layout: {
      showCharacter:
        typeof layoutRaw.showCharacter === 'boolean'
          ? layoutRaw.showCharacter
          : defaults.layout.showCharacter,
      showBubble:
        typeof layoutRaw.showBubble === 'boolean'
          ? layoutRaw.showBubble
          : defaults.layout.showBubble,
      characterScale: clampNumber(
        layoutRaw.characterScale,
        0.6,
        1.5,
        defaults.layout.characterScale,
      ),
      bubbleScale: clampNumber(
        layoutRaw.bubbleScale,
        0.8,
        1.4,
        defaults.layout.bubbleScale,
      ),
      characterX: clampNumber(
        layoutRaw.characterX,
        -25,
        25,
        defaults.layout.characterX,
      ),
      characterY: clampNumber(
        layoutRaw.characterY,
        -15,
        25,
        defaults.layout.characterY,
      ),
      bubblePosition: layoutRaw.bubblePosition === 'below' ? 'below' : 'above',
    },
    customCss:
      typeof root.customCss === 'string' ? root.customCss.slice(0, 4000) : '',
  };
}

/* ------------------------------- helpers -------------------------------- */

function cssUrl(url: string): string {
  return `url("${url.replace(/\\/g, '\\\\').replace(/"/g, '%22')}")`;
}

export const CHECKER_STYLE: CSSProperties = {
  backgroundColor: '#ffffff',
  backgroundImage:
    'linear-gradient(45deg, #dbe4f0 25%, transparent 25%, transparent 75%, #dbe4f0 75%), linear-gradient(45deg, #dbe4f0 25%, transparent 25%, transparent 75%, #dbe4f0 75%)',
  backgroundSize: '18px 18px',
  backgroundPosition: '0 0, 9px 9px',
};

export function backgroundStyleFor(
  background: OverlayBackgroundSettings,
): CSSProperties {
  switch (background.mode) {
    case 'transparent':
      return {};
    case 'solid':
      return { backgroundColor: background.color };
    case 'gradient':
      return {
        backgroundImage: `linear-gradient(${background.gradientAngle}deg, ${background.gradientFrom}, ${background.gradientTo})`,
      };
    case 'image':
      if (!background.imageUrl || !isSafeImageUrl(background.imageUrl)) {
        return {};
      }
      return {
        backgroundColor: '#0b1324',
        backgroundImage: cssUrl(background.imageUrl),
        backgroundSize: background.imageFit,
        backgroundPosition: 'center',
        backgroundRepeat: 'no-repeat',
      };
    case 'video':
      // Video is rendered by a dedicated <video> layer.
      return {};
    case 'preset':
    default: {
      const preset = BACKGROUND_PRESETS.find(
        (item) => item.id === background.presetId,
      );
      return preset ? { ...preset.style } : {};
    }
  }
}

export function backgroundPresetFor(
  background: OverlayBackgroundSettings,
): BackgroundPreset | undefined {
  return background.mode === 'preset'
    ? BACKGROUND_PRESETS.find((preset) => preset.id === background.presetId)
    : undefined;
}

export function backgroundLabel(background: OverlayBackgroundSettings): string {
  switch (background.mode) {
    case 'transparent':
      return 'Transparent';
    case 'solid':
      return 'Solid color';
    case 'gradient':
      return 'Gradient';
    case 'image':
      return background.imageUrl ? 'Image' : 'Image (empty)';
    case 'video':
      return background.videoUrl ? 'Video' : 'Video (empty)';
    case 'preset':
    default:
      return (
        BACKGROUND_PRESETS.find((preset) => preset.id === background.presetId)
          ?.label ?? 'Scene preset'
      );
  }
}

export function describeOverlaySettings(settings: OverlaySettings): string {
  const parts: string[] = [backgroundLabel(settings.background)];
  const ambientCount = settings.effects.ambient.length;
  if (ambientCount > 0) {
    parts.push(
      `${ambientCount} ambient effect${ambientCount === 1 ? '' : 's'}`,
    );
  }
  if (settings.customCss.trim()) parts.push('custom CSS');
  return parts.join(' · ');
}

export const VIDEO_SWATCH_STYLE: CSSProperties = {
  backgroundColor: '#0b1324',
  backgroundImage:
    'radial-gradient(circle at 50% 45%, rgba(62,242,200,0.35), transparent 55%), linear-gradient(135deg, #0b1324 0%, #1e293b 55%, #334155 100%)',
};

export function backgroundSwatchStyle(
  background: OverlayBackgroundSettings,
): CSSProperties {
  if (background.mode === 'transparent') return CHECKER_STYLE;
  if (background.mode === 'video') {
    return background.videoUrl.trim() ? VIDEO_SWATCH_STYLE : CHECKER_STYLE;
  }
  const style = backgroundStyleFor(background);
  return Object.keys(style).length > 0 ? style : CHECKER_STYLE;
}

export function primaryBackgroundStyle(
  settings: OverlaySettings,
): CSSProperties {
  return backgroundSwatchStyle(settings.background);
}
