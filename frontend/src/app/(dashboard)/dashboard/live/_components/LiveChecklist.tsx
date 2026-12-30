'use client';

import Link from 'next/link';
import { memo } from 'react';
import {
  useLiveChannels,
  useLiveTriggers,
  useOverlays,
} from '../../../_lib/selectors';
import { DashIcon } from '../../../_components/DashIcon';

function LiveChecklistInner() {
  const liveChannels = useLiveChannels();
  const overlays = useOverlays();
  const liveTriggers = useLiveTriggers();
  const activeChannels = liveChannels.filter(
    (channel) => channel.is_active,
  ).length;
  const activeOverlays = overlays.filter((overlay) => overlay.is_active).length;
  const enabledTriggers = liveTriggers.filter(
    (trigger) => trigger.is_enabled,
  ).length;

  const steps = [
    {
      title: 'Connect a channel',
      detail:
        activeChannels > 0
          ? `${activeChannels} active channel${activeChannels === 1 ? '' : 's'}`
          : 'Add a TikTok Live or YouTube channel.',
      done: activeChannels > 0,
      link: { href: '/dashboard/channels', label: 'Open channels' },
    },
    {
      title: 'Create an overlay',
      detail:
        activeOverlays > 0
          ? `${activeOverlays} active overlay${activeOverlays === 1 ? '' : 's'} with an OBS URL.`
          : 'Assign a character and copy the browser-source URL.',
      done: activeOverlays > 0,
      link: { href: '/dashboard/overlays', label: 'Open overlays' },
    },
    {
      title: 'Add live triggers',
      detail:
        enabledTriggers > 0
          ? `${enabledTriggers} enabled trigger${enabledTriggers === 1 ? '' : 's'} ready to match.`
          : 'Map a gift, follow or membership to an animation or line.',
      done: enabledTriggers > 0,
      link: { href: '/dashboard/triggers', label: 'Open triggers' },
    },
    {
      title: 'Start the session',
      detail: 'Use the Go live form, then send a test event.',
      done: false,
      link: null,
    },
  ];

  return (
    <section className="dash-card h-fit p-5 sm:p-6">
      <h2 className="text-[18px] font-extrabold text-ink">
        Before you go live
      </h2>
      <p className="mt-1 text-[13px] leading-relaxed text-ink/60">
        Four quick checks so the first test event lands on your overlay.
      </p>
      <ol className="mt-5 flex list-none flex-col gap-3">
        {steps.map((step, index) => (
          <li
            key={step.title}
            className="flex items-start gap-3 border-2 border-ink/10 bg-mist p-3"
          >
            <span className="flex h-8 w-8 flex-none items-center justify-center border-2 border-ink bg-white font-pixel text-[9px] text-ink">
              {step.done ? <DashIcon name="check" size={15} /> : index + 1}
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-[14px] font-extrabold text-ink">
                  {step.title}
                </h3>
                <span
                  className={
                    step.done
                      ? 'dash-badge dash-badge--success'
                      : 'dash-badge dash-badge--neutral'
                  }
                >
                  {step.done ? 'Ready' : 'To do'}
                </span>
              </div>
              <p className="mt-1 text-[12px] leading-relaxed font-semibold text-ink/65">
                {step.detail}
              </p>
              {step.link ? (
                <Link
                  href={step.link.href}
                  className="mt-2 inline-flex text-[12px] font-extrabold text-ink underline decoration-2 underline-offset-2 hover:decoration-[#0891b2]"
                >
                  {step.link.label}
                </Link>
              ) : null}
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-4 border-t-2 border-dashed border-ink/10 pt-3 text-[12px] leading-relaxed font-medium text-ink/60">
        Tip: open the overlay preview in a second tab before sending events.
        Playback in this demo comes from browser storage; the backend WebSocket
        gateway will drive OBS when the live runtime is connected.
      </p>
    </section>
  );
}

export const LiveChecklist = memo(LiveChecklistInner);
