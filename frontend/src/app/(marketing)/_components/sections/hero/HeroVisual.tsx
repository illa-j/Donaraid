import { HERO_CLICK_CLIPS } from '../../data/characters';
import { SceneErrorBoundary } from '../../three/SceneErrorBoundary';
import { BoltFallback } from '../../three/BoltFallback';
import { BoltFigure } from '../../three/BoltFigure';
import { PixelIcon } from '../../ui/PixelIcon';
import './hero.css';

/**
 * Hero stage: interactive 3D Bolt surrounded by floating live-stream HUD
 * chips. If the 3D scene crashes, the boundary swaps in the static cutout so
 * the composition stays intact.
 */
export function HeroVisual() {
  return (
    <div className="hero-stage relative order-1 mx-auto flex w-full max-w-[460px] items-center justify-center lg:order-2 lg:max-w-none">
      <div className="relative flex items-center justify-center">
        <SceneErrorBoundary
          fallback={
            <div
              className="hero-robot relative z-10 flex shrink-0 items-center justify-center"
              aria-hidden="true"
            >
              <BoltFallback className="h-[86%] w-auto max-w-none object-contain" />
            </div>
          }
        >
          <BoltFigure
            variant="hero"
            greet
            tilt
            clickClips={HERO_CLICK_CLIPS}
            bootDelayMs={650}
            className="hero-robot relative z-10 shrink-0"
            ariaLabel="Bolt, the 3D Donaraid robot — click to make it react"
          />
        </SceneErrorBoundary>

        <div className="hero-chip hero-chip--live">
          <span className="live-dot live-dot--rose" aria-hidden="true" />
          <span className="font-pixel text-[8px] text-white">LIVE</span>
          <span className="hero-chip__stat text-[11px] font-bold text-white/75">
            1,284<span className="hidden sm:inline"> watching</span>
          </span>
        </div>

        <div className="hero-chip hero-chip--gift">
          <PixelIcon name="rose" size={24} palette={{}} />
          <span className="flex flex-col gap-1">
            <span className="hero-chip__title text-[12px] leading-none font-extrabold text-ink">
              Mia sent a Rose
            </span>
            <span className="hero-chip__sub font-pixel text-[7px] leading-none text-ink/65">
              BLOWS A KISS
            </span>
          </span>
        </div>

        <div className="hero-chip hero-chip--chat">
          <span className="hero-chip__chat text-[12px] leading-none whitespace-nowrap">
            <span className="font-extrabold text-cyan-700">pixel_fan</span>
            <span className="text-ink/75"> do a backflip!</span>
          </span>
        </div>

        <PixelIcon
          name="spark"
          size={18}
          className="hero-spark hero-spark--1"
        />
        <PixelIcon
          name="spark"
          size={12}
          palette={{ m: '#ffd23f', k: '#0b1324', w: '#ffffff' }}
          className="hero-spark hero-spark--2"
        />
      </div>
    </div>
  );
}
