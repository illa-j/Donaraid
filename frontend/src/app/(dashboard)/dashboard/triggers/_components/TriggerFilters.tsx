'use client';

import {
  EVENT_TYPES,
  EVENT_TYPE_LABELS,
  PLATFORMS,
  PLATFORM_LABELS,
} from '../../../_lib/live';
import type { LiveEventType, LivePlatform } from '../../../_lib/types';

export interface TriggerFilterValues {
  readonly query: string;
  readonly platformFilter: 'all' | LivePlatform;
  readonly typeFilter: 'all' | LiveEventType;
}

export function TriggerFilters({
  values,
  shown,
  total,
  onChange,
  onClear,
}: {
  readonly values: TriggerFilterValues;
  readonly shown: number;
  readonly total: number;
  readonly onChange: (patch: Partial<TriggerFilterValues>) => void;
  readonly onClear: () => void;
}) {
  const hasFilters =
    values.query.trim() !== '' ||
    values.platformFilter !== 'all' ||
    values.typeFilter !== 'all';
  return (
    <div className="dash-card mb-4 p-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <label htmlFor="trigger-search" className="dash-label">
            Search
          </label>
          <input
            id="trigger-search"
            type="search"
            className="dash-input"
            value={values.query}
            placeholder="Event, key, character…"
            onChange={(event) => onChange({ query: event.target.value })}
          />
        </div>
        <div>
          <label htmlFor="trigger-filter-platform" className="dash-label">
            Platform
          </label>
          <select
            id="trigger-filter-platform"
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
        <div>
          <label htmlFor="trigger-filter-type" className="dash-label">
            Event type
          </label>
          <select
            id="trigger-filter-type"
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
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-[12px] font-bold text-ink/65">
          {shown} of {total} triggers · ordered by priority
        </p>
        {shown > 0 && hasFilters ? (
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
