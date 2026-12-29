export type StepVisualId = 'character' | 'gifts' | 'live';

export interface HowItWorksStep {
  readonly id: string;
  readonly number: string;
  readonly tag: string;
  readonly title: string;
  readonly description: string;
  readonly visual: StepVisualId;
}

export const HOW_IT_WORKS_STEPS: readonly HowItWorksStep[] = [
  {
    id: 'character',
    number: '1',
    tag: 'READY OR AI',
    title: 'Pick or create a character',
    description:
      'Start with a ready-made 3D character and its animation pack — or generate your own from an idea: photo, 3D model and custom moves.',
    visual: 'character',
  },
  {
    id: 'gifts',
    number: '2',
    tag: 'NO CODE',
    title: 'Map gifts to animations',
    description:
      'Rose = wink. Guitar = riff solo. Rocket = blast-off. Use a ready animation or generate a new one, then attach it to any gift. No code, no keyframes.',
    visual: 'gifts',
  },
  {
    id: 'live',
    number: '3',
    tag: '24/7',
    title: 'Go live. Stay live.',
    description:
      'Connect TikTok Live or YouTube Live, hit Start and let autopilot run the show. Your character chats, reacts and performs while you do literally anything else.',
    visual: 'live',
  },
] as const;
