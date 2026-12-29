import { CTA_CLICK_CLIPS } from '../data/characters';
import { BoltFigure } from '../three/BoltFigure';
import { Paint } from '../ui/Paint';
import { PixelIcon } from '../ui/PixelIcon';
import { WaitlistForm } from './final-cta/WaitlistForm';
import './final-cta/final-cta.css';

const PERKS: readonly string[] = [
  '60 free minutes',
  'Pay as you go',
  'No subscription',
];

export function FinalCta() {
  return (
    <section
      id="early-access"
      aria-labelledby="early-access-heading"
      tabIndex={-1}
      className="outline-none on-dark relative overflow-hidden bg-ink py-20 text-white md:py-28"
    >
      <div className="cta-bg" aria-hidden="true" />

      <div className="container-x relative z-10">
        <div className="mx-auto flex max-w-[780px] flex-col items-center text-center">
          <Paint
            tone="dark"
            as="p"
            className="font-pixel text-[9px] leading-none tracking-[0.12em] text-white/75 uppercase md:text-[10px]"
          >
            <span className="text-gradient-bright">[07]</span> EARLY ACCESS
          </Paint>

          <BoltFigure
            variant="compact"
            greet
            tilt
            clickClips={CTA_CLICK_CLIPS}
            className="relative mt-5 h-[142px] w-[142px] sm:h-[160px] sm:w-[160px]"
            ariaLabel="Bolt, the 3D Donaraid robot — click to say hi"
          />

          <Paint
            tone="dark"
            as="h2"
            id="early-access-heading"
            delay={80}
            className="mt-4 font-pixel text-[clamp(1.15rem,3.2vw,2.5rem)] leading-[1.42] text-white"
          >
            READY TO
            <br />
            <span className="text-gradient-bright">GO LIVE?</span>
          </Paint>

          <Paint
            tone="dark"
            as="p"
            delay={160}
            className="mt-5 max-w-[540px] text-[16px] leading-[1.75] text-white/70 md:text-[17px]"
          >
            Join the waitlist and be first through the doors when Donaraid
            opens. Early birds get 60 free live minutes to test their character.
          </Paint>

          <Paint tone="dark" delay={220} className="mt-8 w-full max-w-[540px]">
            <WaitlistForm />
          </Paint>

          <Paint tone="dark" delay={280} className="mt-7">
            <ul className="flex list-none flex-wrap items-center justify-center gap-x-6 gap-y-2.5 px-1 text-[12px] font-bold tracking-[0.06em] text-white/55 uppercase">
              {PERKS.map((perk) => (
                <li key={perk} className="flex items-center gap-2">
                  <PixelIcon name="check" size={12} />
                  {perk}
                </li>
              ))}
            </ul>
          </Paint>
        </div>
      </div>
    </section>
  );
}
