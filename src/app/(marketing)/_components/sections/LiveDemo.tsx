import { SectionHeading } from '../ui/SectionHeading';
import { LiveDemoExperience } from './live-demo/LiveDemoExperience';

export function LiveDemo() {
  return (
    <section
      id="demo"
      aria-labelledby="demo-heading"
      tabIndex={-1}
      className="outline-none on-dark relative overflow-hidden border-y-2 border-ink bg-ink py-20 text-white md:py-28"
    >
      <div className="demo-bg" aria-hidden="true" />

      <div className="container-x relative z-10">
        <SectionHeading
          tone="dark"
          id="demo-heading"
          index="01"
          eyebrow="Live demo"
          title={
            <>
              SEND A GIFT.
              <br />
              <span className="text-gradient-bright">WATCH IT HAPPEN.</span>
            </>
          }
          description="Tap a gift and the robot performs, instantly. This is the exact loop your viewers will play with in your live chat."
        />

        <LiveDemoExperience />
      </div>
    </section>
  );
}
