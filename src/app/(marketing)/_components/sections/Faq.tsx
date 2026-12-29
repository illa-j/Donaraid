import { FAQS } from '../data/faq';
import { PLATFORMS } from '../data/navigation';
import { Paint } from '../ui/Paint';
import { SectionHeading } from '../ui/SectionHeading';
import { FaqItem } from './faq/FaqItem';

export function Faq() {
  return (
    <section
      id="faq"
      aria-labelledby="faq-heading"
      tabIndex={-1}
      className="outline-none relative bg-paper py-20 md:py-28"
    >
      <div className="container-x grid gap-10 lg:grid-cols-[0.82fr_1.18fr] lg:gap-14">
        <div className="lg:sticky lg:top-[110px] lg:self-start">
          <SectionHeading
            id="faq-heading"
            index="06"
            eyebrow="FAQ"
            title={
              <>
                QUESTIONS,
                <br />
                <span className="text-gradient">ANSWERED.</span>
              </>
            }
          />
          <Paint
            as="p"
            delay={220}
            className="mt-6 max-w-[380px] text-[15px] leading-[1.75] text-ink/65"
          >
            Still unsure about something? Join the waitlist and reply to our
            welcome email — a human (not the robot) will answer.
          </Paint>
          <Paint delay={260} className="mt-6 flex flex-wrap gap-2">
            {PLATFORMS.map((platform) => (
              <span
                key={platform}
                className="inline-flex items-center gap-2 border-2 border-ink bg-white px-2.5 py-2 font-pixel text-[8px] leading-none text-ink"
              >
                <span
                  className="h-2 w-2 border border-ink bg-mint"
                  aria-hidden="true"
                />
                {platform.toUpperCase()}
              </span>
            ))}
          </Paint>
        </div>

        <Paint className="flex flex-col gap-3.5">
          {FAQS.map((entry, index) => (
            <FaqItem
              key={entry.question}
              entry={entry}
              defaultOpen={index === 0}
            />
          ))}
        </Paint>
      </div>
    </section>
  );
}
