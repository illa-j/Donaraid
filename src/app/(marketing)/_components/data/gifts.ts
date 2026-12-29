import type { IconName } from '../ui/pixel-icons';
import type { BoltClipId } from '../three/bolt-types';

export type GiftId = 'rose' | 'lollipop' | 'guitar' | 'rocket' | 'crown';

export type ChatTone = 'cyan' | 'mint' | 'rose' | 'amber' | 'white';

export interface Gift {
  readonly id: GiftId;
  readonly name: string;
  readonly price: number;
  readonly icon: IconName;
  /** Short label shown in the gift menu. */
  readonly action: string;
  /** Line the robot says when the gift lands. */
  readonly line: string;
  /** Fake viewer name shown in the gift toast. */
  readonly sender: string;
  /** Fake viewer reaction appended to chat. */
  readonly reaction: string;
  /** How long the performance lasts (ms); matches the 3D clip length. */
  readonly duration: number;
  /** Accent colour used for the icon tile and stream glow. */
  readonly color: string;
}

export const GIFTS: readonly Gift[] = [
  {
    id: 'rose',
    name: 'Rose',
    price: 1,
    icon: 'rose',
    action: 'Blows a kiss',
    line: "Aww, a rose for me? You're making my LEDs blush.",
    sender: 'Mia',
    reaction: 'so cute!!',
    duration: 3000,
    color: '#ff5c8a',
  },
  {
    id: 'lollipop',
    name: 'Lollipop',
    price: 5,
    icon: 'lollipop',
    action: 'Happy dance',
    line: 'Sugar rush! Somebody turn up the beat!',
    sender: 'Leo',
    reaction: 'dance dance dance',
    duration: 4000,
    color: '#ffd23f',
  },
  {
    id: 'guitar',
    name: 'Guitar',
    price: 50,
    icon: 'guitar',
    action: 'Riff solo',
    line: 'Turn it up! This riff goes out to everyone in chat.',
    sender: 'Nova',
    reaction: 'PLAY IT LOUDER',
    duration: 3500,
    color: '#a78bfa',
  },
  {
    id: 'rocket',
    name: 'Rocket',
    price: 500,
    icon: 'rocket',
    action: 'Blast-off + remix',
    line: 'Blast-off! Somebody catch me!',
    sender: 'Kai',
    reaction: "ROCKET LET'S GOOO",
    duration: 3500,
    color: '#fb923c',
  },
  {
    id: 'crown',
    name: 'Crown',
    price: 1000,
    icon: 'crown',
    action: 'Royal mode',
    line: 'Bow before the Pixel King! Okay, okay — one royal wave.',
    sender: 'Zoe',
    reaction: 'ALL HAIL THE KING',
    duration: 3500,
    color: '#ffd23f',
  },
] as const;

/** Each gift triggers the matching animation clip on the 3D model. */
export const GIFT_CLIPS: Record<GiftId, BoltClipId> = {
  rose: 'kiss',
  lollipop: 'dance',
  guitar: 'riff',
  rocket: 'blast',
  crown: 'royal',
};

export interface ChatLine {
  readonly id: number;
  readonly user: string;
  readonly text: string;
  readonly tone: ChatTone;
}

export interface InitialChatLine {
  readonly user: string;
  readonly text: string;
  readonly tone: ChatTone;
}

export const INITIAL_CHAT: readonly InitialChatLine[] = [
  { user: 'pixel_fan', text: 'yo robo, do something cool!', tone: 'cyan' },
  {
    user: 'DONA',
    text: "Send a gift and I'll make it worth your coins.",
    tone: 'mint',
  },
] as const;
