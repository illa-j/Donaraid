import { ButtonLink } from '../ui/ButtonLink';
import { Paint } from '../ui/Paint';
import { SectionHeading } from '../ui/SectionHeading';
import { BoltCard } from './characters/BoltCard';
import { CharacterLab } from './characters/CharacterLab';
import './characters/characters.css';

export function Characters() {
  return (
    <section
      id="characters"
      aria-labelledby="characters-heading"
      tabIndex={-1}
      className="outline-none on-dark relative overflow-hidden bg-ink py-20 text-white md:py-28"
    >
      <div className="characters-bg" aria-hidden="true" />

      <div className="container-x relative z-10">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between lg:gap-12">
          <SectionHeading
            tone="dark"
            id="characters-heading"
            index="03"
            eyebrow="Characters"
            title={
              <>
                MEET THE CAST.
                <br />
                <span className="text-gradient-bright">MAKE YOUR OWN.</span>
              </>
            }
          />
          <Paint
            tone="dark"
            as="p"
            delay={200}
            className="max-w-[450px] text-[15px] leading-[1.75] text-white/65 lg:pb-1.5"
          >
            Every character is fully 3D and animated for every gift. Pick a
            ready-made preset — or generate a brand-new one from a single idea.
          </Paint>
        </div>

        <div className="mt-12 grid gap-6 lg:mt-14 lg:grid-cols-[0.92fr_1.08fr]">
          <Paint tone="dark" className="h-full">
            <BoltCard />
          </Paint>

          <Paint tone="dark" delay={140} className="h-full">
            <CharacterLab />
          </Paint>
        </div>

        <Paint
          tone="dark"
          delay={220}
          className="mt-8 flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <p className="max-w-[560px] text-[15px] leading-relaxed font-semibold text-white/70">
            Ready-made or made from scratch — every character is yours to name,
            voice and remix.
          </p>
          <ButtonLink
            href="#early-access"
            variant="primary"
            className="shrink-0"
          >
            Create your character
          </ButtonLink>
        </Paint>
      </div>
    </section>
  );
}
