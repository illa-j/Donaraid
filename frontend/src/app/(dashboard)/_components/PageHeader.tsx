import type { ReactNode } from 'react';

interface PageHeaderProps {
  readonly eyebrow?: string;
  readonly title: string;
  readonly description?: string;
  readonly actions?: ReactNode;
}

export function PageHeader({
  eyebrow = 'Creator panel',
  title,
  description,
  actions,
}: PageHeaderProps) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p className="font-pixel text-[8px] leading-none tracking-[0.12em] text-ink/65 uppercase">
          {eyebrow}
        </p>
        <h1 className="mt-2.5 text-[clamp(1.45rem,3vw,2rem)] leading-tight font-extrabold tracking-[-0.025em] text-ink">
          {title}
        </h1>
        {description ? (
          <p className="mt-2 max-w-[680px] text-[14px] leading-relaxed text-ink/65">
            {description}
          </p>
        ) : null}
      </div>
      {actions ? (
        <div className="flex flex-wrap items-center gap-2">{actions}</div>
      ) : null}
    </div>
  );
}
