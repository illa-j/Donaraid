'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import { useHydrated, useStreamSessions } from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';
import { PageHeader } from '../../../_components/PageHeader';
import { ActiveSessionCard } from './ActiveSessionCard';
import { GoLiveForm } from './GoLiveForm';
import { LiveChecklist } from './LiveChecklist';
import { LiveFeed } from './LiveFeed';
import { LiveStudioHelpCard } from './LiveStudioHelpCard';
import { SessionHistory } from './SessionHistory';
import { TestEventPanel } from './TestEventPanel';

export function LiveStudioView() {
  const hydrated = useHydrated();
  const streamSessions = useStreamSessions();
  const [notice, setNotice] = useState<string | null>(null);

  const activeSession =
    streamSessions.find((session) => session.status === 'live') ?? null;
  const sessions = useMemo(
    () =>
      [...streamSessions].sort((a, b) =>
        b.created_at.localeCompare(a.created_at),
      ),
    [streamSessions],
  );

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading live studio…
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow="Live"
        title="Live studio"
        description="Go live on TikTok Live or YouTube, send test events and watch them match triggers, queue for the OBS overlay and finish playing."
        actions={
          <>
            <Link
              href="/dashboard/triggers"
              className="dash-btn dash-btn--primary"
            >
              <DashIcon name="triggers" size={15} />
              Manage triggers
            </Link>
            <Link
              href="/dashboard/live-events"
              className="dash-btn dash-btn--secondary"
            >
              <DashIcon name="events" size={15} />
              Event journal
            </Link>
          </>
        }
      />
      {notice ? (
        <p
          role="status"
          className="mb-5 border-2 border-[#047857] bg-[#ecfdf5] px-3 py-2.5 text-[13px] font-semibold text-[#065f46]"
        >
          {notice}
        </p>
      ) : null}
      <LiveStudioHelpCard />
      {activeSession ? (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
          <div className="flex flex-col gap-6">
            <ActiveSessionCard
              key={activeSession.id}
              session={activeSession}
              onNotice={setNotice}
            />
            <TestEventPanel
              key={`test-${activeSession.id}`}
              session={activeSession}
            />
          </div>
          <LiveFeed session={activeSession} />
        </div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
          <GoLiveForm onNotice={setNotice} />
          <LiveChecklist />
        </div>
      )}
      <SessionHistory sessions={sessions} />
    </div>
  );
}
