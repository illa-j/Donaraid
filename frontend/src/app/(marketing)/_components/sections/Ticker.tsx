import { TICKER_ITEMS } from '../data/ticker';
import { PixelIcon } from '../ui/PixelIcon';

const SPARK_PALETTE = { k: '#3ef2c8', m: '#3ef2c8', w: '#ffffff' };

interface TickerProps {
  readonly reverse?: boolean;
}

export function Ticker({ reverse = false }: TickerProps) {
  return (
    <div
      className="relative overflow-hidden border-y-2 border-ink bg-ink py-3.5 text-white select-none"
      aria-hidden="true"
    >
      <div
        className={`ticker-track flex w-max items-center ${
          reverse ? 'ticker-track--reverse' : ''
        }`}
      >
        {[0, 1].map((copy) => (
          <div key={copy} className="flex shrink-0 items-center">
            {TICKER_ITEMS.map((item) => (
              <span key={item} className="flex items-center">
                <span className="px-5 font-pixel text-[10px] tracking-[0.06em] whitespace-nowrap uppercase md:px-7 md:text-[11px]">
                  {item}
                </span>
                <PixelIcon name="spark" size={12} palette={SPARK_PALETTE} />
              </span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
