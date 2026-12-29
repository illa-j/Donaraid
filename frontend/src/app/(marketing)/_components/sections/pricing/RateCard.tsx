import { PRICING } from '../../data/pricing';
import { ButtonLink } from '../../ui/ButtonLink';
import { PixelIcon } from '../../ui/PixelIcon';

export function RateCard() {
  return (
    <div className="flex h-full flex-col border-2 border-ink bg-white p-6 text-ink shadow-[8px_8px_0_0_#3ef2c8] sm:p-8">
      <div className="flex items-center justify-between gap-4">
        <span className="border-2 border-ink bg-ink px-2.5 py-2 font-pixel text-[8px] leading-none text-white">
          PAY AS YOU GO
        </span>
        <PixelIcon name="coin" size={26} />
      </div>

      <div className="mt-7 flex flex-wrap items-end gap-x-3 gap-y-2">
        <span className="font-pixel text-[clamp(2.3rem,5vw,3.5rem)] leading-none text-ink">
          ${PRICING.ratePerMinute.toFixed(2)}
        </span>
        <span className="pb-1 text-[15px] font-bold text-ink/65">
          / live minute
        </span>
      </div>
      <p className="mt-3 text-[14px] leading-relaxed font-semibold text-ink/60">
        First {PRICING.freeMinutes} minutes free · Billed per second · Top up
        from ${PRICING.minTopUp}
      </p>

      <ul className="mt-7 flex flex-col gap-3.5 border-t-2 border-dashed border-ink/15 pt-7">
        {PRICING.included.map((item) => (
          <li
            key={item}
            className="flex items-start gap-3 text-[15px] leading-snug font-semibold text-ink/80"
          >
            <span className="mt-0.5 flex h-5 w-5 flex-none items-center justify-center border-2 border-ink bg-mint">
              <PixelIcon
                name="check"
                size={11}
                palette={{ k: '#0b1324', m: '#0b1324' }}
              />
            </span>
            {item}
          </li>
        ))}
      </ul>

      <div className="mt-auto flex flex-col gap-3 pt-8 sm:flex-row sm:items-center">
        <ButtonLink href="#early-access" variant="primary">
          Get early access
        </ButtonLink>
        <span className="text-[13px] leading-snug font-semibold text-ink/60">
          No card required.
          <br className="hidden sm:block" /> 60 free minutes for early users.
        </span>
      </div>
    </div>
  );
}
