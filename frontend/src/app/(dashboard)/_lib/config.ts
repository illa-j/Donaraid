export const DASHBOARD_STORAGE_KEY = 'donaraid_dashboard_v1';

/**
 * Placeholder generation prices until final product pricing is announced.
 * 1 credit = 1 Telegram Star for the demo wallet.
 */
export const GENERATION_COSTS = {
  character: 20,
  animation: 10,
} as const;

export const CREDIT_PACKAGES = [
  { credits: 100, stars: 100, label: 'Starter' },
  { credits: 250, stars: 250, label: 'Creator' },
  { credits: 500, stars: 500, label: 'Studio' },
  { credits: 1000, stars: 1000, label: 'Agency' },
] as const;

/** Fake worker timing used by the local demo before the RunPod backend is wired. */
export const GENERATION_TIMING = {
  queueMs: 450,
  processMs: 650,
  completeMs: 1700,
} as const;

export const SEED_DATE = '2026-12-29T10:00:00.000Z';

export const LIVE_EVENT_TIMING = {
  queueMs: 300,
  playMs: 2000,
} as const;
