export const WEEKS_PER_MONTH = 52 / 12;

/* Pricing — placeholder numbers, easy to change in one place. */
export const PRICING = {
  ratePerMinute: 0.09,
  freeMinutes: 60,
  minTopUp: 10,
  defaultHoursPerWeek: 8,
  minHoursPerWeek: 1,
  maxHoursPerWeek: 40,
  presets: [
    { label: 'Casual', hours: 4 },
    { label: 'Serious', hours: 12 },
    { label: 'Non-stop', hours: 30 },
  ],
  included: [
    'Every gift action, animation and skin swap',
    'Chat brain + natural text-to-speech voice',
    'Vertical 1080×1920 stream for TikTok Live & YouTube Live',
    'Cloud autopilot — no PC left running overnight',
    'Top up from $10 · credits stay in your balance until you use them',
  ],
} as const;

export interface CostEstimate {
  readonly monthlyMinutes: number;
  readonly monthlyCost: number;
}

/** Estimated monthly airtime + cost for a given number of live hours per week. */
export function estimateMonthlyCost(hoursPerWeek: number): CostEstimate {
  const clamped = Math.min(
    PRICING.maxHoursPerWeek,
    Math.max(PRICING.minHoursPerWeek, hoursPerWeek),
  );
  const monthlyMinutes = Math.round(clamped * 60 * WEEKS_PER_MONTH);
  return {
    monthlyMinutes,
    monthlyCost: monthlyMinutes * PRICING.ratePerMinute,
  };
}

/** 0–100 % fill for the cost slider track. */
export function sliderFillPercentage(hoursPerWeek: number): number {
  const range = PRICING.maxHoursPerWeek - PRICING.minHoursPerWeek;
  const clamped = Math.min(
    PRICING.maxHoursPerWeek,
    Math.max(PRICING.minHoursPerWeek, hoursPerWeek),
  );
  return Math.round(((clamped - PRICING.minHoursPerWeek) / range) * 100);
}
