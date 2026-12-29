import type { HowItWorksStep } from '../../data/how-it-works';
import { Paint } from '../../ui/Paint';
import { StepVisual } from './StepVisual';

interface StepCardProps {
  readonly step: HowItWorksStep;
  readonly index: number;
}

export function StepCard({ step, index }: StepCardProps) {
  return (
    <Paint
      as="li"
      delay={index * 110}
      className="flex min-w-0 flex-col border-2 border-ink bg-white p-5 shadow-[5px_5px_0_0_#0b1324] sm:p-6"
    >
      <div className="flex items-center justify-between gap-3">
        <span className="text-gradient font-pixel text-[28px] leading-none">
          0{step.number}
        </span>
        <span className="border-2 border-ink bg-mist px-2 py-1.5 font-pixel text-[8px] leading-none text-ink">
          {step.tag}
        </span>
      </div>

      <div className="pixel-grid-soft mt-5 flex h-[176px] min-w-0 items-center border-2 border-ink/10 bg-mist p-4">
        <div className="h-full w-full min-w-0">
          <StepVisual visual={step.visual} />
        </div>
      </div>

      <h3 className="mt-5 text-[20px] leading-tight font-extrabold tracking-[-0.015em] text-ink">
        {step.title}
      </h3>
      <p className="mt-2.5 text-[15px] leading-relaxed text-ink/65">
        {step.description}
      </p>
    </Paint>
  );
}
