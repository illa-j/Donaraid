import type { LiveEvent } from '../../../_lib/types';
import type { EventFilterValues } from './EventFilters';

export interface EventSearchEntry {
  readonly event: LiveEvent;
  readonly haystack: string;
}

export function createEventSearchIndex(
  events: readonly LiveEvent[],
): readonly EventSearchEntry[] {
  return events.map((event) => ({
    event,
    haystack: [
      event.event_name,
      event.event_key,
      event.overlay_id,
      event.actor_username ?? '',
      event.actor_display_name ?? '',
    ]
      .join('\n')
      .toLowerCase(),
  }));
}

export function filterAndSortEvents(
  index: readonly EventSearchEntry[],
  filters: Omit<EventFilterValues, 'query'>,
  query: string,
): LiveEvent[] {
  const needle = query.trim().toLowerCase();
  return index
    .filter(({ event, haystack }) => {
      if (
        filters.overlayFilter !== 'all' &&
        event.overlay_id !== filters.overlayFilter
      ) {
        return false;
      }
      if (
        filters.statusFilter !== 'all' &&
        event.status !== filters.statusFilter
      ) {
        return false;
      }
      if (
        filters.typeFilter !== 'all' &&
        event.event_type !== filters.typeFilter
      ) {
        return false;
      }
      if (
        filters.platformFilter !== 'all' &&
        event.platform !== filters.platformFilter
      ) {
        return false;
      }
      if (!needle) return true;
      return haystack.includes(needle);
    })
    .map(({ event }) => event)
    .sort(
      (a, b) =>
        b.occurred_at.localeCompare(a.occurred_at) || b.id.localeCompare(a.id),
    );
}
