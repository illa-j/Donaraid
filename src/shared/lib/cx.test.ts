import { describe, expect, it } from 'vitest';
import { cx } from './cx';

describe('cx', () => {
  it('joins truthy class names with single spaces', () => {
    expect(cx('btn', false, null, undefined, 'btn-primary')).toBe(
      'btn btn-primary',
    );
  });

  it('returns an empty string when nothing is truthy', () => {
    expect(cx(false, null, undefined, '')).toBe('');
  });
});
