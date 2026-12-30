'use client';

import Link from 'next/link';
import { memo, useState } from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import { useEndStreamSessionMutation } from '../../../_lib/api/mutations';
import { formatDateTime } from '../../../_lib/format';
import { channelLabel, overlaySourceUrl } from '../../../_lib/live';
import {
  useChannelById,
  useCharacterById,
  useOverlayById,
  useSessionEventStats,
} from '../../../_lib/selectors';
import type { StreamSession } from '../../../_lib/types';
import { DashIcon } from '../../../_components/DashIcon';
import { InlineConfirm } from '../../../_components/InlineConfirm';
import { PlatformBadge } from '../../../_components/StatusBadge';
import { statusToneClass, type StatusTone } from './helpers';

function ActiveSessionCardInner({
  session,
  onNotice,
}: {
  readonly session: StreamSession;
  readonly onNotice: (message: string) => void;
}) {
  const channel = useChannelById(session.channel_id);
  const overlay = useOverlayById(session.overlay_id);
  const character = useCharacterById(session.character_id);
  const { total, played, active } = useSessionEventStats(session.id);
  const endStreamSession = useEndStreamSessionMutation();
  const [message, setMessage] = useState<{
    tone: StatusTone;
    text: string;
  } | null>(null);

  const origin =
    typeof window !== 'undefined' ? window.location.origin : undefined;
  const url = overlay ? overlaySourceUrl(overlay.token, origin) : null;

  const copyUrl = async () => {
    if (!url) return;
    setMessage(null);
    try {
      await navigator.clipboard.writeText(url);
      setMessage({ tone: 'ok', text: 'Overlay URL copied.' });
    } catch {
      setMessage({
        tone: 'warn',
        text: 'Could not access the clipboard — select and copy the URL manually.',
      });
    }
  };

  const handleEnd = async () => {
    setMessage(null);
    try {
      await endStreamSession.mutateAsync(session.id);
      onNotice(
        'Live session ended. Pending events were marked as failed and will not play.',
      );
    } catch (cause) {
      setMessage({
        tone: 'error',
        text: toApiErrorMessage(cause),
      });
    }
  };

  return (
    <section className="dash-card dash-card--dark on-dark overflow-hidden">
      <div className="flex flex-wrap items-center gap-2 border-b-2 border-white/15 bg-white/5 px-5 py-3 sm:px-6">
        <span className="relative flex h-3 w-3" aria-hidden="true">
          <span className="absolute inline-flex h-full w-full rounded-full bg-[#fb7185] opacity-75 motion-safe:animate-ping" />
          <span className="relative inline-flex h-3 w-3 rounded-full bg-[#fb7185]" />
        </span>
        <span className="font-pixel text-[9px] tracking-[0.12em] text-white uppercase">
          On air
        </span>
        <span className="ml-auto">
          <PlatformBadge platform={session.platform} />
        </span>
      </div>

      <div className="p-5 sm:p-6">
        <h2 className="text-[20px] leading-tight font-extrabold break-words text-white">
          {session.title ||
            `${channelLabel(channel ?? { display_name: null, handle: null, external_channel_id: 'Live stream' })}`}
        </h2>
        <p className="mt-1.5 text-[13px] font-medium text-white/70">
          Started {formatDateTime(session.started_at)} · {total} event
          {total === 1 ? '' : 's'} · {played} played
          {active > 0 ? ` · ${active} in queue` : ''}
        </p>

        <dl className="mt-5 grid gap-3 sm:grid-cols-2">
          <div className="border-2 border-white/20 bg-white/5 px-3 py-2.5">
            <dt className="font-pixel text-[7px] tracking-[0.1em] text-white/65 uppercase">
              Character
            </dt>
            <dd className="mt-1.5 text-[14px] font-extrabold text-white">
              {character?.name ?? 'Unavailable'}
            </dd>
          </div>
          <div className="border-2 border-white/20 bg-white/5 px-3 py-2.5">
            <dt className="font-pixel text-[7px] tracking-[0.1em] text-white/65 uppercase">
              Channel
            </dt>
            <dd className="mt-1.5 text-[14px] font-extrabold break-words text-white">
              {channel ? channelLabel(channel) : 'Unavailable'}
            </dd>
          </div>
        </dl>

        <div className="mt-4">
          <p className="font-pixel text-[7px] tracking-[0.1em] text-white/65 uppercase">
            OBS browser source
          </p>
          {url ? (
            <div className="mt-2 flex flex-col gap-2">
              <code
                tabIndex={0}
                className="min-w-0 overflow-x-auto border-2 border-white/25 bg-white/10 px-3 py-2 font-mono text-[12px] leading-relaxed break-all text-white select-all"
              >
                {url}
              </code>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="dash-btn dash-btn--mint dash-btn--sm"
                  onClick={copyUrl}
                >
                  <DashIcon name="external" size={14} />
                  Copy URL
                </button>
                <Link
                  href={`/overlay/${overlay?.token ?? ''}`}
                  target="_blank"
                  rel="noreferrer"
                  className="dash-btn dash-btn--secondary dash-btn--sm"
                >
                  <DashIcon name="live" size={14} />
                  Open overlay preview
                </Link>
              </div>
            </div>
          ) : (
            <p className="mt-2 text-[13px] font-semibold text-white/75">
              Overlay unavailable — end this session and pick another overlay.
            </p>
          )}
        </div>

        {message ? (
          <p
            role={message.tone === 'error' ? 'alert' : 'status'}
            className={`mt-4 ${statusToneClass(message.tone)}`}
          >
            {message.text}
          </p>
        ) : null}

        <div className="mt-5 flex flex-wrap items-center gap-3 border-t-2 border-dashed border-white/20 pt-4">
          <InlineConfirm
            label="End live session"
            confirmLabel="End session now"
            disabled={endStreamSession.isPending}
            onConfirm={() => void handleEnd()}
          />
          <p className="text-[12px] font-semibold text-white/65">
            Ending stops matching for this session and cancels events still in
            the queue.
          </p>
        </div>
      </div>
    </section>
  );
}

export const ActiveSessionCard = memo(ActiveSessionCardInner);
