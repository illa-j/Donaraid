import { describe, expect, it } from 'vitest';
import {
  OVERLAY_ANIMATION_CLIPS,
  animationClipLabel,
  isBoltClipId,
  resolveAnimationClip,
} from './animation-clips';

describe('overlay animation clip mapping', () => {
  it('maps the seeded animation records to real 3D clips', () => {
    expect(
      resolveAnimationClip({
        name: 'Wave hello',
        description: 'A friendly wave to greet new viewers.',
      }),
    ).toBe('wave');
    expect(
      resolveAnimationClip({
        name: 'Happy dance',
        description: 'A celebratory dance for bigger gifts.',
      }),
    ).toBe('dance');
    expect(
      resolveAnimationClip({
        name: 'Spin jump',
        description: 'A bouncy jump and flip for rocket-level moments.',
      }),
    ).toBe('spin_jump');
    expect(resolveAnimationClip(null)).toBeNull();
  });

  it('maps generated animations by prompt / name keywords', () => {
    const cases: Array<[string, string]> = [
      ['Rocket launch', 'blast'],
      ['Blow a kiss to chat', 'kiss'],
      ['Air guitar riff', 'riff'],
      ['Royal crown pose', 'royal'],
      ['Moonwalk across the stage', 'moonwalk'],
      ['Cheerful walk', 'walk'],
      ['Talk and gesture', 'talk'],
      ['Cheer and laugh', 'cheer'],
      ['Shrug it off', 'shrug'],
      ['Bow politely', 'bow'],
      ['360 spin', 'turntable'],
    ];
    for (const [name, clip] of cases) {
      expect(resolveAnimationClip({ name, description: name })).toBe(clip);
    }
    // Unknown prompts still get a visible performance instead of standing still.
    expect(
      resolveAnimationClip({ name: 'Neon fox pilot', description: null }),
    ).toBe('cheer');
  });

  it('exposes preview clip choices and validates clip ids', () => {
    expect(OVERLAY_ANIMATION_CLIPS.length).toBeGreaterThanOrEqual(12);
    expect(new Set(OVERLAY_ANIMATION_CLIPS.map((clip) => clip.id)).size).toBe(
      OVERLAY_ANIMATION_CLIPS.length,
    );
    expect(animationClipLabel('wave')).toBe('Wave');
    expect(isBoltClipId('dance')).toBe(true);
    expect(isBoltClipId('idle')).toBe(true);
    expect(isBoltClipId('moonwalk')).toBe(true);
    expect(isBoltClipId('not-a-clip')).toBe(false);
    expect(isBoltClipId(42)).toBe(false);
  });
});
