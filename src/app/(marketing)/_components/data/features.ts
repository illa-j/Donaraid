export type FeatureId =
  'gift-engine' | 'chat-brain' | 'voice' | 'autopilot' | 'skins' | 'analytics';

export type FeatureVisualId =
  'gift-map' | 'chat' | 'waveform' | 'autopilot' | 'swatches' | 'analytics';

export interface FeatureDefinition {
  readonly id: FeatureId;
  readonly kicker: string;
  readonly title: string;
  readonly description: string;
  readonly visual: FeatureVisualId;
  readonly className: string;
  readonly chips?: readonly string[];
}

export const FEATURES: readonly FeatureDefinition[] = [
  {
    id: 'gift-engine',
    kicker: '01 / REACTIONS',
    title: 'Gift-to-action engine',
    description:
      'Turn any gift into a moment: lines, animations, mini-games, skin swaps or a full stage show. Use ready-made moves or generate new ones for your character — no code, no keyframes.',
    visual: 'gift-map',
    className: 'md:col-span-2 lg:col-span-7',
  },
  {
    id: 'chat-brain',
    kicker: '02 / CHAT',
    title: 'Chat brain',
    description:
      'Reads the room, answers comments, welcomes newcomers and remembers your regulars. No awkward silence, even at 3 a.m.',
    visual: 'chat',
    className: 'md:col-span-2 lg:col-span-5',
  },
  {
    id: 'voice',
    kicker: '03 / VOICE',
    title: 'Voice with attitude',
    description:
      "Natural text-to-speech with emotion, lip-sync and your character's own way of talking.",
    visual: 'waveform',
    className: 'md:col-span-1 lg:col-span-4',
  },
  {
    id: 'autopilot',
    kicker: '04 / AUTOPILOT',
    title: '24/7 autopilot',
    description:
      'Keeps the show going between gifts with banter, mini-games and call-to-actions. It never gets tired, bored or off-script.',
    visual: 'autopilot',
    className: 'md:col-span-1 lg:col-span-4',
  },
  {
    id: 'skins',
    kicker: '05 / STYLE',
    title: 'Skins & overlays',
    description:
      "Swap palettes, outfits, frames and on-screen alerts to match your channel's vibe — or the gift that just landed.",
    visual: 'swatches',
    className: 'md:col-span-2 lg:col-span-4',
  },
  {
    id: 'analytics',
    kicker: '06 / ANALYTICS',
    title: 'Analytics that show what pays',
    description:
      "See which gifts, actions and time slots keep viewers watching. Double down on what works, drop what doesn't.",
    visual: 'analytics',
    className: 'md:col-span-2 lg:col-span-12',
    chips: ['GIFT REVENUE BY ACTION', 'PEAK HOURS', 'CHAT HEALTH'],
  },
] as const;
