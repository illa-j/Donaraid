import { formatNumber } from '@/shared/lib/format';
import { cx } from '@/shared/lib/cx';
import type { Gift } from '../../data/gifts';
import { PixelIcon } from '../../ui/PixelIcon';

interface GiftMenuProps {
  readonly gifts: readonly Gift[];
  readonly effect: Gift | null;
  readonly stats: { readonly gifts: number; readonly coins: number };
  readonly sfxOn: boolean;
  readonly onToggleSfx: () => void;
  readonly onSendGift: (gift: Gift) => void;
  readonly line: string | null;
}

export function GiftMenu({
  gifts,
  effect,
  stats,
  sfxOn,
  onToggleSfx,
  onSendGift,
  line,
}: GiftMenuProps) {
  return (
    <div className="border-2 border-ink bg-white p-4 text-ink shadow-[6px_6px_0_0_#3ef2c8] sm:p-5 md:p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="font-pixel text-[10px] tracking-[0.08em] text-ink">
            GIFT MENU
          </h3>
          <p className="mt-2.5 text-[13px] leading-snug font-medium text-ink/60">
            Pick a gift — the robot performs instantly.
          </p>
        </div>
        <button
          type="button"
          className={cx('sfx-toggle', sfxOn && 'is-on')}
          aria-pressed={sfxOn}
          onClick={onToggleSfx}
        >
          SFX {sfxOn ? 'ON' : 'OFF'}
        </button>
      </div>

      <div className="mt-5 flex flex-col gap-2.5">
        {gifts.map((gift) => {
          const isActive = effect?.id === gift.id;
          return (
            <button
              key={gift.id}
              type="button"
              className={cx('gift-row', isActive && 'is-active')}
              onClick={() => onSendGift(gift)}
            >
              <span className="sr-only">Send gift: </span>
              <span
                className="gift-row__icon"
                style={{
                  backgroundColor: `color-mix(in srgb, ${gift.color} 16%, #ffffff)`,
                }}
              >
                <PixelIcon name={gift.icon} size={26} />
              </span>
              <span className="min-w-0 flex-1 text-left">
                <span className="block text-[15px] leading-tight font-extrabold text-ink">
                  {gift.name}
                </span>{' '}
                <span className="mt-1 block truncate text-[13px] leading-tight font-medium text-ink/60">
                  {gift.action}
                </span>
              </span>{' '}
              <span className="gift-row__price">
                <PixelIcon name="coin" size={12} />
                {formatNumber(gift.price)}
              </span>
            </button>
          );
        })}
      </div>

      <div className="mt-5 grid grid-cols-2 gap-4 border-t-2 border-dashed border-ink/15 pt-4">
        <div>
          <p className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Gifts sent
          </p>
          <p className="mt-2.5 font-pixel text-[18px] leading-none text-ink">
            {stats.gifts}
          </p>
        </div>
        <div className="border-l-2 border-ink/10 pl-4">
          <p className="font-pixel text-[7px] tracking-[0.08em] text-ink/65 uppercase">
            Coins tipped
          </p>
          <p className="mt-2.5 font-pixel text-[18px] leading-none text-ink">
            {formatNumber(stats.coins)}
          </p>
        </div>
      </div>

      <p className="mt-4 text-[12px] leading-relaxed font-medium text-ink/60">
        Scripted demo. In your channel, you choose what every gift triggers —
        phrases, dances, mini-games or full-on shows.
      </p>

      <p className="sr-only" role="status" aria-live="polite">
        {line ? `Dona says: ${line}` : ''}
      </p>
    </div>
  );
}
