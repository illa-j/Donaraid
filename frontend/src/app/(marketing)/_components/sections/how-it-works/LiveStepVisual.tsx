import type { CSSProperties } from 'react';
import { PixelIcon } from '../../ui/PixelIcon';

const PLATFORMS = ['TIKTOK LIVE', 'YOUTUBE LIVE'] as const;

export function LiveStepVisual() {
  return (
    <div className="flex h-full flex-col justify-center gap-2.5">
      {PLATFORMS.map((platform) => (
        <div
          key={platform}
          className="flex items-center justify-between gap-3 border-2 border-ink bg-white px-3 py-2.5"
        >
          <span className="font-pixel text-[8px] text-ink">{platform}</span>
          <span className="flex h-5 w-5 items-center justify-center border-2 border-ink bg-mint">
            <PixelIcon
              name="check"
              size={11}
              palette={{ k: '#0b1324', m: '#0b1324' }}
            />
          </span>
        </div>
      ))}
      <div className="mt-1 flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
        <span className="inline-flex items-center gap-2 border-2 border-ink bg-[#d81e45] px-3 py-2 font-pixel text-[8px] leading-none text-white shadow-[2px_2px_0_#0b1324]">
          <span
            className="live-dot"
            style={{ '--dot-color': '#ffffff' } as CSSProperties}
            aria-hidden="true"
          />
          ON AIR
        </span>
        <span className="text-right">
          <span className="block font-pixel text-[6px] leading-none text-ink/65">
            UPTIME
          </span>
          <span className="mt-1.5 block font-pixel text-[9px] leading-none text-ink">
            00:42:17
          </span>
        </span>
      </div>
    </div>
  );
}
