import { ButtonLink } from '../ui/ButtonLink';
import { PixelIcon } from '../ui/PixelIcon';
import { HeroVisual } from './hero/HeroVisual';

const TRUST_POINTS: readonly string[] = [
  '60 free minutes at launch',
  'Pay as you go',
  'No subscription',
];

export function Hero() {
  return (
    <section
      aria-labelledby="hero-heading"
      tabIndex={-1}
      className="outline-none relative overflow-hidden bg-paper pt-[100px] pb-8 md:pt-[112px] md:pb-12"
    >
      <div className="hero-glow" aria-hidden="true" />
      <div className="hero-grid" aria-hidden="true" />

      <div className="container-x relative z-10 flex justify-center">
        <p className="hero-pill">
          <span className="live-dot" aria-hidden="true" />
          <span className="hidden sm:inline">
            AI live streamer for TikTok Live &amp; YouTube Live
          </span>
          <span className="text-center sm:hidden">
            AI live streamer for TikTok &amp; YouTube Live
          </span>
        </p>
      </div>

      <h1
        id="hero-heading"
        className="hero-wordmark font-pixel text-gradient relative z-10 mt-4 select-none md:mt-5"
      >
        <span className="sr-only">
          Donaraid — 3D AI live streamer with gift animations
        </span>{' '}
        <span aria-hidden="true">DONARAID</span>
      </h1>

      <div className="container-x relative z-10 mt-4 grid items-center gap-5 md:mt-7 md:gap-8 lg:grid-cols-[1.02fr_0.98fr] lg:gap-4">
        <div className="relative z-20 order-2 text-center lg:order-1 lg:text-left">
          <p className="text-[clamp(1.55rem,2.9vw,2.45rem)] leading-[1.14] font-extrabold tracking-[-0.025em] text-ink">
            The AI streamer that{' '}
            <span className="text-gradient">comes alive</span> when viewers send
            gifts.
          </p>
          <p className="mx-auto mt-5 max-w-[540px] text-[16px] leading-[1.75] text-ink/70 md:text-[17px] lg:mx-0">
            Your AI character goes live on TikTok Live and YouTube Live —
            performing for gifts, talking to chat and keeping the show going
            24/7. No camera. No mic. No OBS.
          </p>
          <div className="mt-7 flex flex-col items-stretch justify-center gap-3 sm:flex-row lg:justify-start">
            <ButtonLink href="#early-access" variant="primary">
              Get early access
            </ButtonLink>
            <ButtonLink href="#demo" variant="secondary">
              <PixelIcon
                name="play"
                size={11}
                palette={{ k: 'currentColor' }}
              />
              Try the live demo
            </ButtonLink>
          </div>
          <ul className="mt-6 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-[13px] font-bold text-ink/60 lg:justify-start">
            {TRUST_POINTS.map((point) => (
              <li key={point} className="flex items-center gap-1.5">
                <PixelIcon name="check" size={12} palette={{ m: '#059669' }} />
                {point}
              </li>
            ))}
          </ul>
        </div>

        <HeroVisual />
      </div>
    </section>
  );
}
