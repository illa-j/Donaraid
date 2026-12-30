import { describe, expect, it } from 'vitest';
import {
  OVERLAY_ANIMATION_CLIPS,
  animationClipLabel,
  isBoltClipId,
  isClipName,
  resolveAnimationClip,
} from './animation-clips';

describe('overlay animation clip mapping', () => {
  it('prefers explicit clip_name and falls back to legacy Bolt keyword mapping', () => {
    expect(
      resolveAnimationClip({
        name: 'Wave hello',
        description: 'A friendly wave to greet new viewers.',
        clip_name: null,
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
        clip_name: '',
      }),
    ).toBe('spin_jump');
    expect(
      resolveAnimationClip({
        name: 'Totally custom',
        description: 'whatever',
        clip_name: '  spin_kick  ',
      }),
    ).toBe('spin_kick');
    expect(resolveAnimationClip(null)).toBeNull();
  });

  it('maps legacy animations by prompt / name keywords', () => {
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
    expect(
      resolveAnimationClip({ name: 'Neon fox pilot', description: null }),
    ).toBe('cheer');
  });

  it('exposes preview fallback clips, labels arbitrary clip names and validates strings', () => {
    expect(OVERLAY_ANIMATION_CLIPS.length).toBeGreaterThanOrEqual(12);
    expect(new Set(OVERLAY_ANIMATION_CLIPS.map((clip) => clip.id)).size).toBe(
      OVERLAY_ANIMATION_CLIPS.length,
    );
    expect(animationClipLabel('wave')).toBe('Wave');
    expect(animationClipLabel('spin_kick')).toBe('Spin kick');
    expect(animationClipLabel('my-custom_clip')).toBe('My custom clip');
    expect(isClipName('spin_kick')).toBe(true);
    expect(isClipName('  ')).toBe(false);
    expect(isClipName(42)).toBe(false);
    expect(isBoltClipId('dance')).toBe(true);
    expect(isBoltClipId('not-a-clip')).toBe(false);
  });
});
