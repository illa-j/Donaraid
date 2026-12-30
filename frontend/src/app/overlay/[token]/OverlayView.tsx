'use client';

import { useOverlaySettings } from '@/app/(dashboard)/_lib/selectors';
import { usePublicOverlay } from '@/app/(dashboard)/_lib/api/queries';
import { toAnimation, toCharacter } from '@/app/(dashboard)/_lib/api/adapters';
import { ApiError } from '@/shared/api/client';
import { OverlayLiveView } from './_components/OverlayLiveView';

export function OverlayView({ token }: { readonly token: string }) {
  const query = usePublicOverlay(token);
  const snapshot = query.data;
  const settings = useOverlaySettings(snapshot?.id ?? '', token);

  if (query.isPending) {
    return <main className="obs-overlay" aria-label="Live overlay" />;
  }

  if (query.isError) {
    const notFound =
      query.error instanceof ApiError && query.error.status === 404;
    return (
      <main className="obs-overlay" aria-label="Live overlay">
        <div className="obs-status" role="alert">
          <p className="font-pixel text-[10px] tracking-[0.1em] uppercase">
            Overlay unavailable
          </p>
          <p className="mt-3 text-[14px] leading-relaxed font-semibold">
            {notFound
              ? 'This overlay is inactive or the browser-source token is invalid. Copy the URL again from Dashboard → Overlays.'
              : 'Could not load this overlay from the API. Check your connection and reload the browser source.'}
          </p>
        </div>
      </main>
    );
  }

  if (!snapshot)
    return <main className="obs-overlay" aria-label="Live overlay" />;

  if (!snapshot.is_active) {
    return (
      <main className="obs-overlay" aria-label="Live overlay">
        <div className="obs-status" role="status">
          <p className="font-pixel text-[10px] tracking-[0.1em] uppercase">
            Overlay paused
          </p>
          <p className="mt-3 text-[14px] leading-relaxed font-semibold">
            This overlay is inactive. Activate it in Dashboard → Overlays to let
            live events play again.
          </p>
        </div>
      </main>
    );
  }

  const character = toCharacter(snapshot.character);
  const animations = snapshot.animations.map(toAnimation);

  return (
    <main className="obs-overlay" aria-label="Live overlay">
      <OverlayLiveView
        token={token}
        character={character}
        animations={animations}
        settings={settings}
      />
    </main>
  );
}
