'use client';

import { memo, useState } from 'react';
import { cx } from '@/shared/lib/cx';
import { DashIcon } from '../DashIcon';

function StartHereGuideInner() {
  const [guideOpen, setGuideOpen] = useState(false);
  return (
    <section
      aria-labelledby="overlay-guide-heading"
      className="border-2 border-ink/20 bg-white p-4"
    >
      <div className="flex items-start gap-3">
        <span
          className="flex h-9 w-9 flex-none items-center justify-center border-2 border-ink bg-coin"
          aria-hidden="true"
        >
          <DashIcon name="spark" size={17} />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
                Start here
              </p>
              <h3
                id="overlay-guide-heading"
                className="mt-1.5 text-[18px] font-extrabold text-ink"
              >
                What each block means &amp; how to build a scene
              </h3>
            </div>
            <span className="xl:hidden">
              <button
                type="button"
                className="dash-btn dash-btn--secondary dash-btn--sm"
                aria-expanded={guideOpen}
                onClick={() => setGuideOpen((value) => !value)}
              >
                {guideOpen ? 'Hide guide' : 'Show guide'}
              </button>
            </span>
          </div>
          <div className={cx('mt-1.5', !guideOpen && 'hidden xl:block')}>
            <p className="text-[13px] leading-relaxed text-ink/70">
              An overlay is the layer on top of your stream in OBS. Settings
              below are stored locally in this browser, and the live preview is
              the real overlay page — it stays pinned in view while you scroll
              and edit.
            </p>
            <ol className="mt-3 flex list-decimal flex-col gap-1.5 pl-4 text-[13px] leading-relaxed text-ink/70">
              <li>
                <strong className="font-extrabold text-ink">
                  Pick a look.
                </strong>{' '}
                Start from Quick themes, or choose a Background (gallery,
                colour, gradient, uploaded image/video) and add Ambient effects.
              </li>
              <li>
                <strong className="font-extrabold text-ink">
                  Choose reactions.
                </strong>{' '}
                In Event reactions pick burst effects for each event type —
                several effects cycle or shuffle. Then open Per-trigger
                reactions to give every gift, follow or paid follow its own
                effect.
              </li>
              <li>
                <strong className="font-extrabold text-ink">
                  Tune layout.
                </strong>{' '}
                Character &amp; bubble layout controls size, position and
                visibility of the speaker and message bubble.
              </li>
              <li>
                <strong className="font-extrabold text-ink">Test it.</strong>{' '}
                Use Preview events (gift, follow, paid follow) and Preview
                animation to test the whole scene without going live, then copy
                the overlay URL into OBS.
              </li>
            </ol>
            <dl className="mt-3 grid gap-3 border-t-2 border-dashed border-ink/10 pt-3 text-[13px] leading-relaxed xl:grid-cols-3">
              <div>
                <dt className="font-extrabold text-ink">Event</dt>
                <dd className="mt-0.5 text-ink/70">
                  What happened on the stream — a viewer sent a Rose, followed
                  or sent a paid follow. Every event is logged in Live events.
                </dd>
              </div>
              <div>
                <dt className="font-extrabold text-ink">Trigger</dt>
                <dd className="mt-0.5 text-ink/70">
                  A rule you create in Triggers: which character, platform,
                  event type and key to match, plus the animation and line to
                  play.
                </dd>
              </div>
              <div>
                <dt className="font-extrabold text-ink">Reaction</dt>
                <dd className="mt-0.5 text-ink/70">
                  The burst effect on this overlay when a trigger fires
                  (confetti, hearts, flash…). A reaction does not change the
                  animation or line — that is the trigger&apos;s job.
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </section>
  );
}

export const StartHereGuide = memo(StartHereGuideInner);
