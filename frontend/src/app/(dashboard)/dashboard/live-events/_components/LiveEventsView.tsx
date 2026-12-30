'use client';

import Link from 'next/link';
import { useDeferredValue, useMemo, useState } from 'react';
import { channelLabel } from '../../../_lib/live';
import {
  useCharacters,
  useHydrated,
  useLiveChannels,
  useLiveEvents,
  useOverlays,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';
import { PageHeader } from '../../../_components/PageHeader';
import { EventCard } from './EventCard';
import {
  createEventSearchIndex,
  filterAndSortEvents,
} from './event-list-utils';
import {
  EventFilters,
  type EventFilterValues,
  type EventOverlayOption,
} from './EventFilters';
import { EventStats } from './EventStats';
import { LiveEventsHelpCard } from './LiveEventsHelpCard';

const INITIAL_FILTERS: EventFilterValues = {
  query: '',
  overlayFilter: 'all',
  statusFilter: 'all',
  typeFilter: 'all',
  platformFilter: 'all',
};

export function LiveEventsView() {
  const hydrated = useHydrated();
  const allEvents = useLiveEvents();
  const overlays = useOverlays();
  const characters = useCharacters();
  const channels = useLiveChannels();
  const [filters, setFilters] = useState<EventFilterValues>(INITIAL_FILTERS);
  const deferredQuery = useDeferredValue(filters.query);
  const { query, overlayFilter, statusFilter, typeFilter, platformFilter } =
    filters;

  const overlayOptions = useMemo<readonly EventOverlayOption[]>(
    () =>
      overlays.map((overlay) => {
        const character = characters.find(
          (item) => item.id === overlay.character_id,
        );
        const channel = channels.find((item) => item.id === overlay.channel_id);
        return {
          id: overlay.id,
          label: `${character?.name ?? 'Overlay'} · ${
            channel ? channelLabel(channel) : overlay.id.slice(0, 8)
          }`,
        };
      }),
    [channels, characters, overlays],
  );

  const eventIndex = useMemo(
    () => createEventSearchIndex(allEvents),
    [allEvents],
  );
  const events = useMemo(
    () =>
      filterAndSortEvents(
        eventIndex,
        { overlayFilter, statusFilter, typeFilter, platformFilter },
        deferredQuery,
      ),
    [
      deferredQuery,
      eventIndex,
      overlayFilter,
      platformFilter,
      statusFilter,
      typeFilter,
    ],
  );

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading live events…
      </div>
    );
  }

  const hasFilters =
    query.trim() !== '' ||
    overlayFilter !== 'all' ||
    statusFilter !== 'all' ||
    typeFilter !== 'all' ||
    platformFilter !== 'all';
  const clearFilters = () => setFilters(INITIAL_FILTERS);
  const overlayLabels = new Map(
    overlayOptions.map((option) => [option.id, option.label]),
  );

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Live events"
        description="Journal of every incoming TikTok Live and YouTube event: which overlay received it, who sent it, its type and key, value and queue status. Duplicate event IDs are ignored per overlay."
        actions={
          <>
            <Link href="/dashboard/live" className="dash-btn dash-btn--primary">
              <DashIcon name="live" size={15} />
              Open live studio
            </Link>
            <Link
              href="/dashboard/triggers"
              className="dash-btn dash-btn--secondary"
            >
              <DashIcon name="triggers" size={15} />
              Triggers
            </Link>
          </>
        }
      />
      <LiveEventsHelpCard />
      <EventStats />
      <EventFilters
        values={filters}
        overlays={overlayOptions}
        shown={events.length}
        total={allEvents.length}
        hasFilters={hasFilters}
        onChange={(patch) =>
          setFilters((current) => ({ ...current, ...patch }))
        }
        onClear={clearFilters}
      />
      {allEvents.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="events"
            title="No live events yet"
            description="Events land here when platforms or your ingest tool send gifts, follows and paid follows. Open Live studio and send a test event to see the full pipeline."
            action={
              <Link
                href="/dashboard/live"
                className="dash-btn dash-btn--primary"
              >
                <DashIcon name="live" size={15} />
                Open live studio
              </Link>
            }
          />
        </div>
      ) : events.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="events"
            title="No events match these filters"
            description="Try another search, overlay, status, event type or platform."
            action={
              <button
                type="button"
                className="dash-btn dash-btn--secondary"
                onClick={clearFilters}
              >
                Clear filters
              </button>
            }
          />
        </div>
      ) : (
        <ul className="flex list-none flex-col gap-4">
          {events.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              overlayLabel={overlayLabels.get(event.overlay_id)}
            />
          ))}
        </ul>
      )}
    </div>
  );
}
