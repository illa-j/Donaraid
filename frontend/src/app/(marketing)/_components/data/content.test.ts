import { describe, expect, it } from 'vitest';
import {
  BOLT_CLIP_LABELS,
  BOLT_EXTRA_ACTIONS,
  BOLT_GIFT_ACTIONS,
  CHARACTER_PIPELINE,
} from './characters';
import { FAQS } from './faq';
import { PRIMARY_NAVIGATION } from './navigation';
import { HOW_IT_WORKS_STEPS } from './how-it-works';
import { FEATURES } from './features';

describe('landing content data', () => {
  it('labels every Bolt clip, including the companion walk cycle', () => {
    /* 13 card actions + idle; walk is reserved for the bottom companion. */
    const actionClips = [...BOLT_GIFT_ACTIONS, ...BOLT_EXTRA_ACTIONS].map(
      (action) => action.clip,
    );
    expect(new Set(actionClips).size).toBe(13);
    expect(Object.keys(BOLT_CLIP_LABELS)).toHaveLength(15);
    expect(BOLT_CLIP_LABELS.walk).toBe('CHEERFUL WALK');
    for (const clip of actionClips) {
      expect(BOLT_CLIP_LABELS[clip]).toBeTruthy();
    }
  });

  it('keeps navigation anchors unique and points them at real sections', () => {
    const hrefs = PRIMARY_NAVIGATION.map((item) => item.href);
    expect(new Set(hrefs).size).toBe(hrefs.length);
    expect(hrefs.every((href) => href.startsWith('#'))).toBe(true);
  });

  it('describes the character lab as three ordered steps', () => {
    expect(CHARACTER_PIPELINE.map((step) => step.number)).toEqual([
      '01',
      '02',
      '03',
    ]);
  });

  it('provides three how-it-works steps, six features and nine FAQs', () => {
    expect(HOW_IT_WORKS_STEPS).toHaveLength(3);
    expect(FEATURES).toHaveLength(6);
    expect(FAQS).toHaveLength(9);
    expect(FAQS.every((faq) => faq.question && faq.answer)).toBe(true);
  });
});
