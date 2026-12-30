'use client';

import type { FieldErrors, UseFormRegister } from 'react-hook-form';
import { PLATFORM_LABELS, channelLabel } from '../../../../_lib/live';
import type { GoLiveFormValues } from '../../../../_lib/schemas';
import type { Character, LiveChannel, Overlay } from '../../../../_lib/types';

export function GoLiveTargetFields({
  register,
  errors,
  activeChannels,
  activeOverlays,
  characters,
  onClearError,
  errorId = 'go-live-error',
}: {
  readonly register: UseFormRegister<GoLiveFormValues>;
  readonly errors: FieldErrors<GoLiveFormValues>;
  readonly activeChannels: readonly LiveChannel[];
  readonly activeOverlays: readonly Overlay[];
  readonly characters: readonly Character[];
  readonly onClearError: () => void;
  readonly errorId?: string;
}) {
  return (
    <div className="mt-5 flex flex-col gap-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="go-live-channel" className="dash-label">
            Channel <span aria-hidden="true">*</span>
          </label>
          <select
            id="go-live-channel"
            className="dash-select"
            disabled={activeChannels.length === 0}
            aria-invalid={Boolean(errors.channel_id)}
            aria-describedby={errors.channel_id ? errorId : undefined}
            {...register('channel_id', { onChange: onClearError })}
          >
            {activeChannels.length === 0 ? (
              <option value="">No active channels</option>
            ) : (
              activeChannels.map((item) => (
                <option key={item.id} value={item.id}>
                  {PLATFORM_LABELS[item.platform]} — {channelLabel(item)}
                </option>
              ))
            )}
          </select>
        </div>
        <div>
          <label htmlFor="go-live-overlay" className="dash-label">
            Overlay <span aria-hidden="true">*</span>
          </label>
          <select
            id="go-live-overlay"
            className="dash-select"
            disabled={activeOverlays.length === 0}
            aria-invalid={Boolean(errors.overlay_id)}
            aria-describedby={errors.overlay_id ? errorId : undefined}
            {...register('overlay_id', { onChange: onClearError })}
          >
            {activeOverlays.length === 0 ? (
              <option value="">No active overlays</option>
            ) : (
              activeOverlays.map((item) => {
                const character = characters.find(
                  (entry) => entry.id === item.character_id,
                );
                return (
                  <option key={item.id} value={item.id}>
                    {character?.name ?? 'Character'} · token …
                    {item.token.slice(-6)}
                  </option>
                );
              })
            )}
          </select>
        </div>
      </div>
      <div>
        <label htmlFor="go-live-title" className="dash-label">
          Stream title (optional)
        </label>
        <input
          id="go-live-title"
          className="dash-input"
          maxLength={255}
          placeholder="Cozy late-night hangout"
          aria-invalid={Boolean(errors.title)}
          aria-describedby={errors.title ? errorId : undefined}
          {...register('title')}
        />
      </div>
    </div>
  );
}
