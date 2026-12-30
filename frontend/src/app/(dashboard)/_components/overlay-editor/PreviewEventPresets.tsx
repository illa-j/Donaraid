'use client';

import {
  EVENT_TYPE_LABELS,
  OVERLAY_EVENT_TYPES,
} from '@/app/overlay/_lib/scene-config';
import { EVENT_PRESETS } from '../../_lib/live';
import type { LivePlatform } from '../../_lib/types';
import { DashIcon } from '../DashIcon';
import type { EventPreset } from '../../_lib/live';

export function PreviewEventPresets({
  previewPlatform,
  onPreviewPreset,
}: {
  readonly previewPlatform: LivePlatform;
  readonly onPreviewPreset: (preset: EventPreset) => void;
}) {
  return (
    <div className="mt-3 flex flex-col gap-2.5">
      {OVERLAY_EVENT_TYPES.map((type) => {
        const presets = EVENT_PRESETS[previewPlatform].filter(
          (preset) => preset.eventType === type,
        );
        return (
          <div key={type} className="border-2 border-ink/10 bg-mist p-3">
            <div className="flex flex-wrap items-baseline gap-2">
              <h4 className="text-[13px] font-extrabold text-ink">
                {EVENT_TYPE_LABELS[type]}
              </h4>
              <span className="text-[11px] font-semibold text-ink/65">
                {type === 'gift'
                  ? 'viewer sends a gift'
                  : type === 'subscription'
                    ? 'follow / free subscription'
                    : 'paid membership / paid subscription'}
              </span>
            </div>
            <div
              role="group"
              aria-label={`${EVENT_TYPE_LABELS[type]} preview presets`}
              className="mt-2 flex flex-wrap gap-2"
            >
              {presets.map((preset) => (
                <button
                  key={preset.key}
                  type="button"
                  className="dash-btn dash-btn--secondary dash-btn--sm"
                  title={`Preview ${EVENT_TYPE_LABELS[type]}: ${preset.name} (${preset.key})`}
                  onClick={() => onPreviewPreset(preset)}
                >
                  <DashIcon name="events" size={13} />
                  {preset.name}
                </button>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
