'use client';

import { EVENT_PRESETS } from '../../../_lib/live';
import type { EventPreset } from '../../../_lib/live';
import type { LivePlatform } from '../../../_lib/types';

export function TestEventPresets({
  platform,
  onApply,
}: {
  readonly platform: LivePlatform;
  readonly onApply: (preset: EventPreset) => void;
}) {
  return (
    <div className="mt-4">
      <p className="dash-label">Quick presets</p>
      <div
        role="group"
        aria-label="Quick preset events"
        className="flex flex-wrap gap-2"
      >
        {EVENT_PRESETS[platform].map((preset) => (
          <button
            key={preset.key}
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={() => onApply(preset)}
          >
            {preset.name}
          </button>
        ))}
      </div>
    </div>
  );
}
