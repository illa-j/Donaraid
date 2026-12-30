'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import {
  useAnimations,
  useCharacters,
  useHydrated,
  useLiveEvents,
  useLiveTriggers,
  useStreamSessions,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { EmptyState } from '../../../_components/EmptyState';
import { PageHeader } from '../../../_components/PageHeader';
import { EventCard } from './EventCard';
import { EventFilters, type EventFilterValues } from './EventFilters';
import { EventStats } from './EventStats';
import { LiveEventsHelpCard } from './LiveEventsHelpCard';

const INITIAL_FILTERS: EventFilterValues = {
  query: '',
  statusFilter: 'all',
  typeFilter: 'all',
  platformFilter: 'all',
};

export function LiveEventsView() {
  const hydrated = useHydrated();
  const allEvents = useLiveEvents();
  const triggers = useLiveTriggers();
  const sessions = useStreamSessions();
  const characters = useCharacters();
  const animations = useAnimations();
  const [filters, setFilters] = useState<EventFilterValues>(INITIAL_FILTERS);
  const { query, statusFilter, typeFilter, platformFilter } = filters;

  const events = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return [...allEvents]
      .filter((event) => {
        if (statusFilter !== 'all' && event.status !== statusFilter)
          return false;
        if (typeFilter !== 'all' && event.event_type !== typeFilter)
          return false;
        if (platformFilter !== 'all' && event.platform !== platformFilter)
          return false;
        if (!needle) return true;
        return (
          event.event_name.toLowerCase().includes(needle) ||
          event.event_key.toLowerCase().includes(needle) ||
          (event.actor_username ?? '').toLowerCase().includes(needle) ||
          (event.actor_display_name ?? '').toLowerCase().includes(needle)
        );
      })
      .sort(
        (a, b) =>
          b.occurred_at.localeCompare(a.occurred_at) ||
          b.id.localeCompare(a.id),
      );
  }, [allEvents, query, statusFilter, typeFilter, platformFilter]);

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading live events…
      </div>
    );
  }

  const hasFilters =
    query.trim() !== '' ||
    statusFilter !== 'all' ||
    typeFilter !== 'all' ||
    platformFilter !== 'all';
  const clearFilters = () => setFilters(INITIAL_FILTERS);

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Live events"
        description="Journal of every incoming TikTok Live and YouTube event: who sent it, which trigger matched, its queue status and what played. Duplicate external event IDs are ignored per session."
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
            description="Events land here when platforms send gifts, follows and memberships. Start a session in Live studio and send a test event to see the full pipeline."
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
            description="Try another search, status, event type or platform."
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
          {events.map((event) => {
            const trigger = event.trigger_id
              ? triggers.find((item) => item.id === event.trigger_id)
              : undefined;
            const session = sessions.find(
              (item) => item.id === event.session_id,
            );
            const character = characters.find(
              (item) => item.id === session?.character_id,
            );
            const animation = trigger?.animation_id
              ? animations.find((item) => item.id === trigger.animation_id)
              : undefined;
            return (
              <EventCard
                key={event.id}
                event={event}
                trigger={trigger}
                session={session}
                character={character}
                animation={animation}
              />
            );
          })}
        </ul>
      )}
    </div>
  );
}
