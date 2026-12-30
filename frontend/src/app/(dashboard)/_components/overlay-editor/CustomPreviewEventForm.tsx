'use client';

import {
  EVENT_TYPE_LABELS,
  OVERLAY_EVENT_TYPES,
  type OverlayEventType,
} from '@/app/overlay/_lib/scene-config';
import { eventKeyPlaceholder } from '../../_lib/live';
import type { LivePlatform } from '../../_lib/types';
import { DashIcon } from '../DashIcon';
import type { Message } from './editor-utils';

export function CustomPreviewEventForm({
  overlayId,
  previewPlatform,
  customEventType,
  setCustomEventType,
  customEventKey,
  setCustomEventKey,
  customActor,
  setCustomActor,
  previewNotice,
  setPreviewNotice,
  onSendCustomPreview,
}: {
  readonly overlayId: string;
  readonly previewPlatform: LivePlatform;
  readonly customEventType: OverlayEventType;
  readonly setCustomEventType: (type: OverlayEventType) => void;
  readonly customEventKey: string;
  readonly setCustomEventKey: (key: string) => void;
  readonly customActor: string;
  readonly setCustomActor: (actor: string) => void;
  readonly previewNotice: Message | null;
  readonly setPreviewNotice: (notice: Message | null) => void;
  readonly onSendCustomPreview: () => void;
}) {
  return (
    <details className="mt-3 border-2 border-dashed border-ink/20 bg-mist p-3">
      <summary className="cursor-pointer text-[13px] font-extrabold text-ink">
        Custom preview event
      </summary>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div>
          <label
            htmlFor={`overlay-preview-custom-type-${overlayId}`}
            className="dash-label"
          >
            Event type
          </label>
          <select
            id={`overlay-preview-custom-type-${overlayId}`}
            className="dash-select"
            value={customEventType}
            onChange={(event) => {
              const next = event.target.value as OverlayEventType;
              setCustomEventType(next);
              setCustomEventKey(next === 'subscription' ? 'default' : '');
              if (previewNotice) setPreviewNotice(null);
            }}
          >
            {OVERLAY_EVENT_TYPES.map((type) => (
              <option key={type} value={type}>
                {EVENT_TYPE_LABELS[type]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label
            htmlFor={`overlay-preview-custom-key-${overlayId}`}
            className="dash-label"
          >
            Event key
          </label>
          <input
            id={`overlay-preview-custom-key-${overlayId}`}
            className="dash-input"
            value={customEventKey}
            maxLength={100}
            readOnly={customEventType === 'subscription'}
            placeholder={eventKeyPlaceholder(previewPlatform, customEventType)}
            onChange={(event) => {
              setCustomEventKey(event.target.value);
              if (previewNotice) setPreviewNotice(null);
            }}
          />
        </div>
        <div className="sm:col-span-2">
          <label
            htmlFor={`overlay-preview-custom-actor-${overlayId}`}
            className="dash-label"
          >
            Viewer username (optional)
          </label>
          <input
            id={`overlay-preview-custom-actor-${overlayId}`}
            className="dash-input"
            value={customActor}
            maxLength={255}
            placeholder="preview_viewer"
            onChange={(event) => setCustomActor(event.target.value)}
          />
        </div>
        <div className="sm:col-span-2">
          <button
            type="button"
            className="dash-btn dash-btn--primary dash-btn--sm"
            onClick={onSendCustomPreview}
          >
            <DashIcon name="events" size={13} />
            Send custom preview
          </button>
        </div>
      </div>
    </details>
  );
}
