'use client';

import { cx } from '@/shared/lib/cx';

export function OverlayIdleChip() {
  return (
    <p className="obs-chip obs-idle-chip" role="status">
      <span
        aria-hidden="true"
        className={cx('obs-chip__dot', 'obs-chip__dot--live')}
      />
      Overlay ready · waiting for events
    </p>
  );
}
