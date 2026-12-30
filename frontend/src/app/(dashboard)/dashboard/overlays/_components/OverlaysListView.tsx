'use client';

import { useOverlays } from '../../../_lib/selectors';
import { EmptyState } from '../../../_components/EmptyState';
import { PageHeader } from '../../../_components/PageHeader';
import { CreateOverlayForm } from './CreateOverlayForm';
import { ObsSetupSection } from './ObsSetupSection';
import { OverlayCard } from './OverlayCard';
import { OverlaysHelpCard } from './OverlaysHelpCard';

export function OverlaysListView({
  notice,
  onNotice,
  onEdit,
}: {
  readonly notice: string | null;
  readonly onNotice: (message: string) => void;
  readonly onEdit: (overlayId: string) => void;
}) {
  const overlays = useOverlays();
  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="OBS overlays"
        description="Each overlay has a permanent browser-source URL and a secret token. Build the full scene right here: ready-made themes, backgrounds, ambient effects, event bursts and custom CSS — stored locally, no backend required."
      />
      {notice ? (
        <p
          role="status"
          className="mb-5 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2.5 text-[13px] font-semibold text-[#065f46]"
        >
          {notice}
        </p>
      ) : null}
      <OverlaysHelpCard />
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)]">
        <section className="min-w-0">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-[18px] font-extrabold text-ink">
              Your overlays
            </h2>
            <span className="dash-badge dash-badge--neutral">
              {overlays.length} total
            </span>
          </div>
          {overlays.length === 0 ? (
            <div className="dash-card p-5">
              <EmptyState
                icon="overlays"
                title="No overlays yet"
                description="Create an overlay for your OBS scene. Keep its token private — anyone with the URL can open it."
              />
            </div>
          ) : (
            <ul className="flex list-none flex-col gap-4">
              {overlays.map((overlay) => (
                <li key={overlay.id}>
                  <OverlayCard overlayId={overlay.id} onEdit={onEdit} />
                </li>
              ))}
            </ul>
          )}
        </section>
        <div className="flex min-w-0 flex-col gap-5">
          <CreateOverlayForm onCreated={onNotice} />
          <ObsSetupSection />
        </div>
      </div>
    </div>
  );
}
