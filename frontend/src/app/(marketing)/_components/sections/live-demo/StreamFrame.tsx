import type { CSSProperties, RefObject } from 'react';
import type { ChatLine, ChatTone, Gift } from '../../data/gifts';
import { BoltFallback } from '../../three/BoltFallback';
import { PixelIcon } from '../../ui/PixelIcon';
import { StreamParticles } from './StreamParticles';

const TONE_CLASSES: Record<ChatTone, string> = {
  cyan: 'text-[#67e8f9]',
  mint: 'text-[#3ef2c8]',
  rose: 'text-[#ff8fab]',
  amber: 'text-[#ffd23f]',
  white: 'text-white',
};

interface StreamFrameProps {
  readonly frameRef: RefObject<HTMLDivElement | null>;
  readonly stageRef: RefObject<HTMLDivElement | null>;
  readonly engineReady: boolean;
  readonly effect: Gift | null;
  readonly runId: number;
  readonly line: string | null;
  readonly chat: readonly ChatLine[];
}

/**
 * Vertical 9:16 stream preview. The 3D Bolt canvas fills the frame; toast,
 * speech bubble, particle layer and chat sit on top with higher z-index.
 */
export function StreamFrame({
  frameRef,
  stageRef,
  engineReady,
  effect,
  runId,
  line,
  chat,
}: StreamFrameProps) {
  return (
    <>
      <div
        ref={frameRef}
        className="stream-frame border-2 border-ink"
        data-effect={effect?.id ?? 'idle'}
      >
        <div className="stream-bg" aria-hidden="true" />

        {/* 3D performer: Bolt — idle loop plus a clip for every gift */}
        <div
          ref={stageRef}
          className="demo-bolt absolute inset-0 z-10"
          data-ready={engineReady}
        >
          <div className="demo-bolt__fallback" aria-hidden="true">
            <BoltFallback className="demo-bolt__fallback-img" />
          </div>
        </div>

        {/* Top bar */}
        <div className="absolute inset-x-0 top-0 z-30 flex items-center justify-between p-3">
          <div className="flex items-center gap-2">
            <span className="stream-live-pill">
              <span className="live-dot live-dot--rose" aria-hidden="true" />
              <span className="font-pixel text-[8px] leading-none">LIVE</span>
            </span>
            <span className="border border-white/15 bg-ink/60 px-2 py-1.5 text-[11px] leading-none font-bold text-white/80">
              1,284 watching
            </span>
          </div>
          <span className="border border-white/15 bg-white/10 px-1.5 py-1.5 font-pixel text-[7px] leading-none text-white/70">
            DEMO
          </span>
        </div>

        {/* Gift toast */}
        {effect ? (
          <div
            key={`toast-${runId}`}
            className="gift-toast"
            style={{ '--toast-dur': `${effect.duration}ms` } as CSSProperties}
          >
            <PixelIcon name={effect.icon} size={20} />
            <span className="text-[12px] leading-none font-extrabold whitespace-nowrap text-ink">
              {effect.sender} sent {effect.name}
            </span>
            <span className="border-2 border-ink bg-coin px-1.5 py-1 font-pixel text-[8px] leading-none text-ink">
              +{effect.price.toLocaleString('en-US')}
            </span>
          </div>
        ) : null}

        {/* Robot speech bubble */}
        {line ? (
          <div
            key={`bubble-${runId}`}
            className="bot-bubble"
            aria-hidden="true"
          >
            {line}
          </div>
        ) : null}

        {/* Particles */}
        {effect ? (
          <StreamParticles key={`fx-${runId}-${effect.id}`} id={effect.id} />
        ) : null}

        {/* Chat */}
        <div className="absolute inset-x-2.5 bottom-2.5 z-30 flex h-[92px] flex-col justify-end gap-1 overflow-hidden border border-white/10 bg-[#060c18]/80 p-2.5">
          {chat.map((item) => (
            <p
              key={item.id}
              className="chat-line text-[11.5px] leading-[1.4] text-white/80"
            >
              <span className={`font-extrabold ${TONE_CLASSES[item.tone]}`}>
                {item.user}:
              </span>{' '}
              {item.text}
            </p>
          ))}
        </div>
      </div>

      <p className="mt-4 text-center font-pixel text-[8px] leading-[1.7] text-white/55">
        SCRIPTED DEMO · NO SIGNUP NEEDED
      </p>
    </>
  );
}
