'use client';

import {
  EVENT_TYPES,
  EVENT_TYPE_LABELS,
  PLATFORMS,
  PLATFORM_LABELS,
} from '../../../_lib/live';
import type {
  LiveEventStatus,
  LiveEventType,
  LivePlatform,
} from '../../../_lib/types';

const STATUS_FILTERS: readonly LiveEventStatus[] = [
  'received',
  'queued',
  'ignored',
  'failed',
];
const STATUS_LABELS: Record<LiveEventStatus, string> = {
  received: 'Received',
  queued: 'Queued',
  ignored: 'Ignored',
  failed: 'Failed',
};

export interface EventOverlayOption {
  readonly id: string;
  readonly label: string;
}

export interface EventFilterValues {
  readonly query: string;
  readonly overlayFilter: 'all' | string;
  readonly statusFilter: 'all' | LiveEventStatus;
  readonly typeFilter: 'all' | LiveEventType;
  readonly platformFilter: 'all' | LivePlatform;
}

export function EventFilters({
  values,
  overlays,
  shown,
  total,
  hasFilters,
  onChange,
  onClear,
}: {
  readonly values: EventFilterValues;
  readonly overlays: readonly EventOverlayOption[];
  readonly shown: number;
  readonly total: number;
  readonly hasFilters: boolean;
  readonly onChange: (patch: Partial<EventFilterValues>) => void;
  readonly onClear: () => void;
}) {
  return (
    <div className="dash-card mt-5 mb-5 p-4">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        <div>
          <label htmlFor="event-search" className="dash-label">
            Search
          </label>
          <input
            id="event-search"
            type="search"
            className="dash-input"
            value={values.query}
            placeholder="Event, key, viewer…"
            onChange={(event) => onChange({ query: event.target.value })}
          />
        </div>
        <div>
          <label htmlFor="event-overlay-filter" className="dash-label">
            Overlay
          </label>
          <select
            id="event-overlay-filter"
            className="dash-select"
            value={values.overlayFilter}
            onChange={(event) =>
              onChange({ overlayFilter: event.target.value })
            }
          >
            <option value="all">All overlays</option>
            {overlays.map((overlay) => (
              <option key={overlay.id} value={overlay.id}>
                {overlay.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="event-status-filter" className="dash-label">
            Status
          </label>
          <select
            id="event-status-filter"
            className="dash-select"
            value={values.statusFilter}
            onChange={(event) =>
              onChange({
                statusFilter: event.target.value as 'all' | LiveEventStatus,
              })
            }
          >
            <option value="all">All statuses</option>
            {STATUS_FILTERS.map((item) => (
              <option key={item} value={item}>
                {STATUS_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="event-type-filter" className="dash-label">
            Event type
          </label>
          <select
            id="event-type-filter"
            className="dash-select"
            value={values.typeFilter}
            onChange={(event) =>
              onChange({
                typeFilter: event.target.value as 'all' | LiveEventType,
              })
            }
          >
            <option value="all">All event types</option>
            {EVENT_TYPES.map((item) => (
              <option key={item} value={item}>
                {EVENT_TYPE_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="event-platform-filter" className="dash-label">
            Platform
          </label>
          <select
            id="event-platform-filter"
            className="dash-select"
            value={values.platformFilter}
            onChange={(event) =>
              onChange({
                platformFilter: event.target.value as 'all' | LivePlatform,
              })
            }
          >
            <option value="all">All platforms</option>
            {PLATFORMS.map((item) => (
              <option key={item} value={item}>
                {PLATFORM_LABELS[item]}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-[12px] font-bold text-ink/65">
          {shown} of {total} events · newest first
        </p>
        {hasFilters && shown > 0 ? (
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={onClear}
          >
            Clear filters
          </button>
        ) : null}
      </div>
    </div>
  );
}
