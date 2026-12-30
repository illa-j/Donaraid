'use client';

import { cx } from '@/shared/lib/cx';
import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { DashIcon } from '../../DashIcon';
import { CUSTOM_BG_MODES } from '../editor-utils';

export function BackgroundModePicker({
  background,
  updateBackground,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  return (
    <div
      role="group"
      aria-label="Custom background type"
      className="flex flex-wrap gap-2"
    >
      {CUSTOM_BG_MODES.map((mode) => {
        const active = background.mode === mode.id;
        return (
          <button
            key={mode.id}
            type="button"
            aria-pressed={active}
            onClick={() => updateBackground({ mode: mode.id })}
            className={cx(
              'dash-btn dash-btn--sm',
              active ? 'dash-btn--mint' : 'dash-btn--secondary',
            )}
          >
            {active ? <DashIcon name="check" size={13} /> : null}
            {mode.label}
          </button>
        );
      })}
    </div>
  );
}
