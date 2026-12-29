import { Paint } from '../ui/Paint';
import { SectionHeading } from '../ui/SectionHeading';
import { CostCalculator } from './pricing/CostCalculator';
import { RateCard } from './pricing/RateCard';
import './pricing/pricing.css';

export function Pricing() {
  return (
    <section
      id="pricing"
      aria-labelledby="pricing-heading"
      tabIndex={-1}
      className="outline-none on-dark relative overflow-hidden bg-ink py-20 text-white md:py-28"
    >
      <div className="pricing-bg" aria-hidden="true" />

      <div className="container-x relative z-10">
        <SectionHeading
          tone="dark"
          id="pricing-heading"
          index="05"
          eyebrow="Pricing"
          title={
            <>
              PAY FOR AIRTIME.
              <br />
              <span className="text-gradient-bright">NOTHING ELSE.</span>
            </>
          }
          description="No subscription. No seats. No monthly fee. Top up a balance and pay only for the seconds you actually go live."
        />

        <div className="mt-12 grid gap-6 lg:mt-14 lg:grid-cols-[1.04fr_0.96fr] lg:items-stretch">
          <Paint tone="dark" className="h-full">
            <RateCard />
          </Paint>
          <Paint tone="dark" delay={140} className="h-full">
            <CostCalculator />
          </Paint>
        </div>
      </div>
    </section>
  );
}
