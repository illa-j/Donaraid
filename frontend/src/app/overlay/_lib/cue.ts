import type { Animation } from '../../(dashboard)/_lib/types';
import type { EventEffectId } from './scene-config';

export interface OverlaySceneCue {
  /** Unique id used to restart the character clip and burst effects. */
  readonly id: string;
  /** Optional context shown in the speech bubble header (local preview only). */
  readonly meta: string | null;
  readonly line: string | null;
  readonly animation: Animation | undefined;
  readonly effect: EventEffectId;
}
