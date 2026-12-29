import { describe, expect, it } from 'vitest';
import { PRICING, estimateMonthlyCost, sliderFillPercentage } from './pricing';

describe('pricing data', () => {
  it('estimates the default eight hours per week at $187 / 2,080 minutes', () => {
    expect(estimateMonthlyCost(PRICING.defaultHoursPerWeek)).toEqual({
      monthlyMinutes: 2080,
      monthlyCost: 2080 * 0.09,
    });
  });

  it('matches the marketing calculator presets', () => {
    expect(estimateMonthlyCost(4)).toEqual({
      monthlyMinutes: 1040,
      monthlyCost: 1040 * 0.09,
    });
    expect(estimateMonthlyCost(30)).toEqual({
      monthlyMinutes: 7800,
      monthlyCost: 702,
    });
  });

  it('clamps out-of-range hour values', () => {
    expect(estimateMonthlyCost(0)).toEqual(estimateMonthlyCost(1));
    expect(estimateMonthlyCost(999)).toEqual(
      estimateMonthlyCost(PRICING.maxHoursPerWeek),
    );
  });

  it('maps hours to a 0-100 slider fill', () => {
    expect(sliderFillPercentage(PRICING.minHoursPerWeek)).toBe(0);
    expect(sliderFillPercentage(PRICING.maxHoursPerWeek)).toBe(100);
    expect(sliderFillPercentage(PRICING.defaultHoursPerWeek)).toBe(18);
  });
});
