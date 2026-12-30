'use client';

import { memo } from 'react';
import { formatDateTime } from '../../../_lib/format';
import { channelLabel, formatSessionLength } from '../../../_lib/live';
import {
  useCharacters,
  useLiveChannels,
  useSessionEventCounts,
} from '../../../_lib/selectors';
import type { StreamSession } from '../../../_lib/types';
import { EmptyState } from '../../../_components/EmptyState';
import {
  PlatformBadge,
  StreamStatusBadge,
} from '../../../_components/StatusBadge';

function SessionHistoryInner({
  sessions,
}: {
  readonly sessions: readonly StreamSession[];
}) {
  const liveChannels = useLiveChannels();
  const characters = useCharacters();
  const eventCounts = useSessionEventCounts();
  const rows = sessions.map((session) => {
    const channel = liveChannels.find((item) => item.id === session.channel_id);
    const character = characters.find(
      (item) => item.id === session.character_id,
    );
    const eventCount = eventCounts[session.id] ?? 0;
    const length =
      session.status === 'live'
        ? 'Live now'
        : formatSessionLength(session.started_at, session.ended_at);
    return { session, channel, character, eventCount, length };
  });

  return (
    <section className="mt-8">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-[18px] font-extrabold text-ink">Session history</h2>
        <span className="dash-badge dash-badge--neutral">
          {sessions.length} session{sessions.length === 1 ? '' : 's'}
        </span>
      </div>

      {sessions.length === 0 ? (
        <div className="dash-card p-5">
          <EmptyState
            icon="live"
            title="No live sessions yet"
            description="Start a session above to connect your channel, overlay and triggers."
          />
        </div>
      ) : (
        <>
          <ul
            aria-label="Session history"
            className="dash-card divide-y-2 divide-ink/10 xl:hidden"
          >
            {rows.map(({ session, channel, character, eventCount, length }) => (
              <li key={session.id} className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-extrabold break-words text-ink">
                      {session.title || 'Live session'}
                    </p>
                    <p className="mt-0.5 font-mono text-[11px] break-all text-ink/60">
                      {session.external_stream_id ?? '—'}
                    </p>
                  </div>
                  <StreamStatusBadge status={session.status} />
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1">
                  <PlatformBadge platform={session.platform} />
                  <span className="text-[12px] font-bold break-words text-ink">
                    {channel ? channelLabel(channel) : 'Deleted channel'}
                  </span>
                  <span className="text-[12px] font-semibold text-ink/65">
                    · {character?.name ?? 'Deleted character'}
                  </span>
                </div>
                <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 border-t-2 border-dashed border-ink/10 pt-3 text-[12px]">
                  <div>
                    <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
                      Started
                    </dt>
                    <dd className="mt-0.5 font-semibold text-ink/80">
                      {formatDateTime(session.started_at)}
                    </dd>
                  </div>
                  <div>
                    <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
                      Length
                    </dt>
                    <dd className="mt-0.5 font-semibold text-ink/80">
                      {length}
                    </dd>
                  </div>
                  <div>
                    <dt className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
                      Events
                    </dt>
                    <dd className="mt-0.5 font-semibold text-ink/80">
                      {eventCount}
                    </dd>
                  </div>
                </dl>
              </li>
            ))}
          </ul>

          <div
            role="region"
            aria-label="Session history table"
            tabIndex={0}
            className="dash-card hidden overflow-x-auto xl:block"
          >
            <table className="dash-table min-w-[760px]">
              <thead>
                <tr>
                  <th scope="col">Session</th>
                  <th scope="col">Platform</th>
                  <th scope="col">Channel / character</th>
                  <th scope="col">Status</th>
                  <th scope="col">Started</th>
                  <th scope="col">Length</th>
                  <th scope="col">Events</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(
                  ({ session, channel, character, eventCount, length }) => (
                    <tr key={session.id}>
                      <td>
                        <p className="font-extrabold text-ink">
                          {session.title || 'Live session'}
                        </p>
                        <p className="mt-0.5 font-mono text-[11px] break-all text-ink/60">
                          {session.external_stream_id ?? '—'}
                        </p>
                      </td>
                      <td>
                        <PlatformBadge platform={session.platform} />
                      </td>
                      <td>
                        <p className="font-bold text-ink">
                          {channel ? channelLabel(channel) : 'Deleted channel'}
                        </p>
                        <p className="mt-0.5 text-[12px] font-semibold text-ink/65">
                          {character?.name ?? 'Deleted character'}
                        </p>
                      </td>
                      <td>
                        <StreamStatusBadge status={session.status} />
                      </td>
                      <td className="whitespace-nowrap">
                        {formatDateTime(session.started_at)}
                      </td>
                      <td className="whitespace-nowrap">{length}</td>
                      <td>{eventCount}</td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

export const SessionHistory = memo(SessionHistoryInner);
