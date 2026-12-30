'use client';

import { PLATFORM_LABELS, channelLabel } from '../../../../_lib/live';
import type { LiveChannel, Overlay } from '../../../../_lib/types';

export function OverlayTargetChannel({
  overlay,
  channels,
  pending,
  onChange,
}: {
  readonly overlay: Overlay;
  readonly channels: readonly LiveChannel[];
  readonly pending: boolean;
  readonly onChange: (channelId: string) => void;
}) {
  const activeChannels = channels.filter(
    (channel) => channel.is_active || channel.id === overlay.channel_id,
  );
  return (
    <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
      <label htmlFor={`overlay-channel-${overlay.id}`} className="dash-label">
        Live channel
      </label>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <select
          id={`overlay-channel-${overlay.id}`}
          className="dash-select sm:max-w-[320px]"
          value={overlay.channel_id}
          disabled={pending || activeChannels.length === 0}
          onChange={(event) => onChange(event.target.value)}
        >
          {activeChannels.length === 0 ? (
            <option value={overlay.channel_id}>Channel unavailable</option>
          ) : null}
          {activeChannels.map((channel) => (
            <option key={channel.id} value={channel.id}>
              {PLATFORM_LABELS[channel.platform]} · {channelLabel(channel)}
              {channel.is_active ? '' : ' (inactive)'}
            </option>
          ))}
        </select>
        <p className="text-[12px] leading-relaxed font-medium text-ink/60">
          Incoming events use the channel&apos;s platform. Only active channels
          can receive events.
        </p>
      </div>
    </div>
  );
}
