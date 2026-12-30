import type { Character, LiveTrigger } from '../../../_lib/types';
import type { TriggerFilterValues } from './TriggerFilters';

export const INITIAL_TRIGGER_FILTERS: TriggerFilterValues = {
  query: '',
  platformFilter: 'all',
  typeFilter: 'all',
};

export function filterAndSortTriggers(
  triggers: readonly LiveTrigger[],
  characters: readonly Character[],
  filters: TriggerFilterValues,
): LiveTrigger[] {
  const needle = filters.query.trim().toLowerCase();
  return [...triggers]
    .filter((trigger) => {
      if (
        filters.platformFilter !== 'all' &&
        trigger.platform !== filters.platformFilter
      ) {
        return false;
      }
      if (
        filters.typeFilter !== 'all' &&
        trigger.event_type !== filters.typeFilter
      ) {
        return false;
      }
      if (!needle) return true;
      const character = characters.find(
        (item) => item.id === trigger.character_id,
      );
      const name = (character?.name ?? 'Deleted character').toLowerCase();
      return (
        trigger.event_name.toLowerCase().includes(needle) ||
        trigger.event_key.toLowerCase().includes(needle) ||
        name.includes(needle) ||
        (trigger.line ?? '').toLowerCase().includes(needle)
      );
    })
    .sort(
      (a, b) =>
        b.priority - a.priority ||
        a.created_at.localeCompare(b.created_at) ||
        a.event_name.localeCompare(b.event_name),
    );
}
