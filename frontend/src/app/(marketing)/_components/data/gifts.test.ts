import { describe, expect, it } from 'vitest';
import { BOLT_CLIP_LABELS } from './characters';
import { GIFTS, GIFT_CLIPS, INITIAL_CHAT } from './gifts';

describe('gifts data', () => {
  it('gives every gift a matching 3D clip with a display label', () => {
    for (const gift of GIFTS) {
      const clip = GIFT_CLIPS[gift.id];
      expect(clip).toBeDefined();
      expect(BOLT_CLIP_LABELS[clip]).toBeTruthy();
      expect(gift.duration).toBeGreaterThan(0);
      expect(gift.price).toBeGreaterThan(0);
    }
  });

  it('maps each gift to a unique clip', () => {
    const clips = Object.values(GIFT_CLIPS);
    expect(new Set(clips).size).toBe(clips.length);
  });

  it('seeds the demo chat with two speaker lines', () => {
    expect(INITIAL_CHAT).toHaveLength(2);
    expect(INITIAL_CHAT[0]?.user).toBe('pixel_fan');
    expect(INITIAL_CHAT[1]?.user).toBe('DONA');
  });
});
