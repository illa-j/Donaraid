import { cx } from '@/shared/lib/cx';
import { FEATURES, type FeatureDefinition } from '../data/features';
import { Paint } from '../ui/Paint';
import { SectionHeading } from '../ui/SectionHeading';
import { FeatureVisual } from './features/FeatureVisual';

const CARD_CLASSES =
  'flex h-full min-w-0 flex-col border-2 border-ink bg-white p-5 shadow-[5px_5px_0_0_#0b1324] sm:p-6';

function FeatureHeader({
  feature,
  showChips = false,
}: {
  readonly feature: FeatureDefinition;
  readonly showChips?: boolean;
}) {
  return (
    <>
      <p className="font-pixel text-[7px] leading-none tracking-[0.1em] text-ink/65 uppercase">
        {feature.kicker}
      </p>
      <h3 className="mt-4 text-[21px] leading-tight font-extrabold tracking-[-0.015em] text-ink">
        {feature.title}
      </h3>
      <p className="mt-2.5 text-[15px] leading-relaxed text-ink/65">
        {feature.description}
      </p>
      {showChips && feature.chips ? (
        <div className="mt-5 flex flex-wrap gap-2">
          {feature.chips.map((chip) => (
            <span
              key={chip}
              className="border-2 border-ink/10 bg-mist px-2.5 py-1.5 font-pixel text-[7px] leading-none text-ink/60"
            >
              {chip}
            </span>
          ))}
        </div>
      ) : null}
    </>
  );
}

export function Features() {
  return (
    <section
      id="features"
      aria-labelledby="features-heading"
      tabIndex={-1}
      className="outline-none relative border-y-2 border-ink bg-mist py-20 md:py-28"
    >
      <div className="container-x">
        <SectionHeading
          id="features-heading"
          index="04"
          eyebrow="Features"
          title={
            <>
              BUILT FOR GIFTS.
              <br />
              <span className="text-gradient">BORN FOR LIVE.</span>
            </>
          }
          description="Everything your character needs to keep a room watching: reactions, chat, voice and autopilot — in one pixel-perfect package."
        />

        <div className="mt-12 grid gap-5 md:mt-14 md:grid-cols-2 lg:grid-cols-12">
          {FEATURES.map((feature, index) => {
            const horizontal = feature.visual === 'analytics';
            return (
              <Paint
                key={feature.id}
                delay={(index % 3) * 60}
                className={cx(CARD_CLASSES, feature.className)}
              >
                {horizontal ? (
                  <div className="grid gap-6 lg:grid-cols-[1fr_1.08fr] lg:items-center">
                    <div>
                      <FeatureHeader feature={feature} showChips />
                    </div>
                    <FeatureVisual visual={feature.visual} />
                  </div>
                ) : (
                  <>
                    <FeatureHeader feature={feature} />
                    <FeatureVisual visual={feature.visual} />
                  </>
                )}
              </Paint>
            );
          })}
        </div>
      </div>
    </section>
  );
}
