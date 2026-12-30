'use client';

import { useEffect, useMemo, useSyncExternalStore } from 'react';
import {
  advanceDemoLiveEvents,
  getDemoLiveServerSnapshot,
  getDemoLiveSnapshot,
  subscribeDemoLive,
} from '@/app/(dashboard)/_lib/demo-live-store';
import type { Animation } from '@/app/(dashboard)/_lib/types';
import type { OverlayEffectsSettings } from '../../_lib/scene-config';
import {
  findActiveDemoSession,
  resolveLiveHighlight,
} from './overlay-live-utils';

export function useDemoLiveHighlight(
  overlayId: string,
  animations: readonly Animation[],
  effects: OverlayEffectsSettings,
) {
  const demoState = useSyncExternalStore(
    subscribeDemoLive,
    getDemoLiveSnapshot,
    getDemoLiveServerSnapshot,
  );

  useEffect(() => {
    const tick = () => advanceDemoLiveEvents(Date.now());
    tick();
    const timer = window.setInterval(tick, 300);
    return () => window.clearInterval(timer);
  }, []);

  const session = useMemo(
    () => findActiveDemoSession(demoState, overlayId),
    [demoState, overlayId],
  );
  const highlight = useMemo(
    () => resolveLiveHighlight(demoState, overlayId, animations, effects),
    [animations, demoState, effects, overlayId],
  );
  return { session, highlight };
}
