import { describe, expect, it } from 'vitest';
import { formatNumber, formatUsd } from './format';

describe('format helpers', () => {
  it('formats whole dollars with thousands separators', () => {
    expect(formatUsd(187.2)).toBe('$187');
    expect(formatUsd(936)).toBe('$936');
  });

  it('formats numbers with thousands separators', () => {
    expect(formatNumber(2080)).toBe('2,080');
    expect(formatNumber(1556)).toBe('1,556');
    expect(formatNumber(1)).toBe('1');
  });
});
