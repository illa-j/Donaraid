import { EVENT_PRESETS } from '../../../_lib/live';
import type { EventPreset } from '../../../_lib/live';
import type { LiveEventType, LivePlatform } from '../../../_lib/types';

export type StatusTone = 'ok' | 'warn' | 'error';

export function statusToneClass(tone: StatusTone): string {
  if (tone === 'error') {
    return 'border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[13px] font-semibold text-[#a3123d]';
  }
  if (tone === 'warn') {
    return 'border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2 text-[13px] font-semibold text-[#92400e]';
  }
  return 'border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[13px] font-semibold text-[#075985]';
}

export function firstPreset(
  platform: LivePlatform,
  eventType: LiveEventType,
): EventPreset {
  const list = EVENT_PRESETS[platform];
  const match =
    list.find((preset) => preset.eventType === eventType) ?? list[0];
  if (!match) throw new Error('No live event presets configured');
  return match;
}
