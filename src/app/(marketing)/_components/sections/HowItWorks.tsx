import { HOW_IT_WORKS_STEPS } from '../data/how-it-works';
import { Paint } from '../ui/Paint';
import { SectionHeading } from '../ui/SectionHeading';
import { StepCard } from './how-it-works/StepCard';

export function HowItWorks() {
  return (
    <section
      id="how"
      aria-labelledby="how-heading"
      tabIndex={-1}
      className="outline-none relative bg-paper py-20 md:py-28"
    >
      <div className="container-x">
        <SectionHeading
          id="how-heading"
          index="02"
          eyebrow="How it works"
          title={
            <>
              GO LIVE IN
              <br />
              <span className="text-gradient">THREE MOVES.</span>
            </>
          }
          description="No camera, no mic, no OBS, no all-nighters. Pick a character, map your gifts, press Start."
        />

        <ol className="mt-12 grid list-none gap-5 md:mt-14 lg:grid-cols-3">
          {HOW_IT_WORKS_STEPS.map((step, index) => (
            <StepCard key={step.id} step={step} index={index} />
          ))}
        </ol>

        <Paint
          as="p"
          delay={120}
          className="mt-9 text-center text-[14px] font-semibold text-ink/65"
        >
          One character. One dashboard.{' '}
          <span className="text-ink">Zero late-night shifts.</span>
        </Paint>
      </div>
    </section>
  );
}
