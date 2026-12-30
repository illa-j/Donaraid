'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  GIFTS,
  GIFT_CLIPS,
  INITIAL_CHAT,
  type ChatLine,
  type Gift,
} from '../../data/gifts';
import type { BoltClipId } from '../../three/bolt-types';
import { useBoltEngine } from '../../three/useBoltEngine';
import { Paint } from '../../ui/Paint';
import { GiftMenu } from './GiftMenu';
import { StreamFrame } from './StreamFrame';
import { playGiftSound } from './sound';
import './demo.css';

const INITIAL_LINES: readonly ChatLine[] = INITIAL_CHAT.map((line, index) => ({
  id: index + 1,
  ...line,
}));

const ROCKET_SHAKE = [
  { transform: 'translate(0, 0)' },
  { transform: 'translate(-3px, 2px)' },
  { transform: 'translate(3px, -2px)' },
  { transform: 'translate(-2px, -1px)' },
  { transform: 'translate(2px, 2px)' },
  { transform: 'translate(0, 0)' },
];

/**
 * The scripted live-demo loop: shared state for the vertical stream frame and
 * the gift menu. Every gift plays its matching 3D clip on Bolt, bumps the
 * counters, appends chat lines and times out back to the idle loop.
 */
export function LiveDemoExperience() {
  const [effect, setEffect] = useState<Gift | null>(null);
  const [runId, setRunId] = useState(0);
  const [line, setLine] = useState<string | null>(null);
  const [chat, setChat] = useState<readonly ChatLine[]>(INITIAL_LINES);
  const [stats, setStats] = useState({ gifts: 0, coins: 0 });
  const [sfxOn, setSfxOn] = useState(false);

  const endTimer = useRef<number | null>(null);
  const lineId = useRef(INITIAL_LINES.length);
  const frameRef = useRef<HTMLDivElement | null>(null);

  const { containerRef, ready, play } = useBoltEngine<BoltClipId>({
    variant: 'stream',
    greet: true,
    tilt: false,
    rootMargin: '320px 0px',
    canvasClassName: 'demo-bolt__canvas',
  });

  const clearEndTimer = useCallback(() => {
    if (endTimer.current !== null) {
      window.clearTimeout(endTimer.current);
      endTimer.current = null;
    }
  }, []);

  useEffect(() => () => clearEndTimer(), [clearEndTimer]);

  const toggleSfx = useCallback(() => setSfxOn((value) => !value), []);

  const sendGift = useCallback(
    (gift: Gift) => {
      clearEndTimer();
      const reduced = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches;

      play(GIFT_CLIPS[gift.id]);

      setEffect(gift);
      setRunId((value) => value + 1);
      setLine(gift.line);
      setStats((prev) => ({
        gifts: prev.gifts + 1,
        coins: prev.coins + gift.price,
      }));
      setChat((prev) => {
        lineId.current += 2;
        const next: ChatLine[] = [
          ...prev,
          {
            id: lineId.current - 1,
            user: gift.sender.toLowerCase(),
            text: gift.reaction,
            tone: 'rose',
          },
          {
            id: lineId.current,
            user: 'DONA',
            text: gift.line,
            tone: 'mint',
          },
        ];
        return next.slice(-3);
      });

      if (sfxOn) playGiftSound(gift.id);

      if (gift.id === 'rocket' && !reduced && frameRef.current) {
        frameRef.current.animate(ROCKET_SHAKE, {
          duration: 380,
          easing: 'steps(6, end)',
        });
      }

      endTimer.current = window.setTimeout(() => {
        endTimer.current = null;
        setEffect(null);
        setLine(null);
      }, gift.duration);
    },
    [clearEndTimer, play, sfxOn],
  );

  return (
    <div className="mt-12 grid items-center gap-12 lg:mt-14 lg:grid-cols-[minmax(0,360px)_minmax(0,1fr)] lg:gap-12 xl:gap-16">
      <Paint tone="dark" className="mx-auto w-full max-w-[340px] lg:mx-0">
        <StreamFrame
          frameRef={frameRef}
          stageRef={containerRef}
          engineReady={ready}
          effect={effect}
          runId={runId}
          line={line}
          chat={chat}
        />
      </Paint>

      <Paint tone="dark" delay={140} className="w-full">
        <GiftMenu
          gifts={GIFTS}
          effect={effect}
          stats={stats}
          sfxOn={sfxOn}
          onToggleSfx={toggleSfx}
          onSendGift={sendGift}
          line={line}
        />
      </Paint>
    </div>
  );
}
