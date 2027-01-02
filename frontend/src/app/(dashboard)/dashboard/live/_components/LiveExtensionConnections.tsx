'use client';

import { formatDateTime } from '../../../_lib/format';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import type {
  Character,
  LiveChannel,
  LiveExtensionConnection,
  Overlay,
} from '../../../_lib/types';
import { extensionOverlayLabel } from './live-extension-label';

export function LiveExtensionConnections({
  connections,
  overlays,
  channels,
  characters,
  pending,
  onRevoke,
}: {
  readonly connections: readonly LiveExtensionConnection[];
  readonly overlays: readonly Overlay[];
  readonly channels: readonly LiveChannel[];
  readonly characters: readonly Character[];
  readonly pending: boolean;
  readonly onRevoke: (connectionId: string) => void;
}) {
  return (
    <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
      <p className="dash-label">Connected browsers</p>
      {connections.length === 0 ? (
        <p className="mt-2 text-[12px] leading-relaxed font-semibold text-ink/60">
          No extension browsers paired yet.
        </p>
      ) : (
        <ul className="mt-2 flex list-none flex-col gap-2">
          {connections.map((connection) => {
            const overlay = overlays.find(
              (item) => item.id === connection.overlay_id,
            );
            return (
              <li
                key={connection.id}
                className="flex flex-wrap items-center gap-2 border-2 border-ink/10 bg-mist px-3 py-2"
              >
                <div className="min-w-0 flex-1">
                  <p className="text-[13px] font-extrabold break-words text-ink">
                    {connection.name ?? 'Browser extension'}
                  </p>
                  <p className="text-[11px] font-semibold break-words text-ink/60">
                    {overlay
                      ? extensionOverlayLabel(overlay, channels, characters)
                      : `Overlay ${connection.overlay_id.slice(0, 8)}`}
                    {' · '}
                    {connection.last_used_at
                      ? `Last event ${formatDateTime(connection.last_used_at)}`
                      : 'No events yet'}
                  </p>
                </div>
                <InlineConfirm
                  label="Revoke"
                  confirmLabel="Revoke connection"
                  disabled={pending}
                  onConfirm={() => onRevoke(connection.id)}
                />
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
