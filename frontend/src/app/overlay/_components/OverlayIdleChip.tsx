'use client';

import { cx } from '@/shared/lib/cx';
import { PLATFORM_LABELS } from '../../(dashboard)/_lib/live';
import type { StreamSession } from '../../(dashboard)/_lib/types';

export function OverlayIdleChip({
  session,
}: {
  readonly session: StreamSession | null;
}) {
  return (
    <p className="obs-chip obs-idle-chip" role="status">
      <span
        aria-hidden="true"
        className={cx(
          'obs-chip__dot',
          session ? 'obs-chip__dot--live' : 'obs-chip__dot--idle',
        )}
      />
      {session
        ? `Live on ${PLATFORM_LABELS[session.platform]} · waiting for events`
        : 'Overlay ready · waiting for live session'}
    </p>
  );
}
