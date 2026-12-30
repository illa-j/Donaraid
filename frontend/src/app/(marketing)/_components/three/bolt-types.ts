export type BoltClipId =
  | 'idle'
  | 'wave'
  | 'kiss'
  | 'dance'
  | 'riff'
  | 'blast'
  | 'royal'
  | 'moonwalk'
  | 'walk'
  | 'spin_jump'
  | 'talk'
  | 'cheer'
  | 'shrug'
  | 'bow'
  | 'turntable';

export type BoltVariant = 'studio' | 'hero' | 'compact' | 'stream' | 'card';

export interface BoltEngineOptions {
  readonly canvas: HTMLCanvasElement;
  readonly container: HTMLElement;
  readonly reducedMotion: boolean;
  /**
   * studio  = 4:3 preset card on a light stage (ground shadow)
   * hero    = tighter crop for the light hero stage (ground shadow)
   * compact = tight floating crop without ground shadow (rail, final CTA)
   * stream  = full 9:16 dark stream frame for the live demo
   * card    = 4:3 dashboard character card stage (ground shadow, 30 fps)
   */
  readonly variant?: BoltVariant;
  /** Optional glTF/GLB source; defaults to the bundled Bolt model. */
  readonly modelUrl?: string;
  /** Wave hello once when the character first enters the viewport. */
  readonly greet?: boolean;
  /** Tilt the model toward the mouse pointer (studio card). */
  readonly tilt?: boolean;
  readonly signal?: AbortSignal;
  readonly onReady: () => void;
  readonly onClipChange: (clip: string) => void;
  /** Fired when a one-shot clip finishes naturally (before returning to idle). */
  readonly onClipFinished?: (clip: string) => void;
}

export interface BoltPlayOptions {
  /** Keep a non-idle clip looping instead of returning to idle when it ends. */
  readonly loop?: boolean;
}

export interface BoltEngine {
  readonly clips: readonly string[];
  readonly play: (clip: string, options?: BoltPlayOptions) => void;
  /** Rotate the character around Y (radians). 0 faces the camera. */
  readonly setFacing: (yaw: number, immediate?: boolean) => void;
  readonly dispose: () => void;
}
