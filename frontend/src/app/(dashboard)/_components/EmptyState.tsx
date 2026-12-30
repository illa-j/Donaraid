import type { ReactNode } from 'react';
import { DashIcon, type DashIconName } from './DashIcon';

interface EmptyStateProps {
  readonly icon?: DashIconName;
  readonly title: string;
  readonly description: string;
  readonly action?: ReactNode;
}

export function EmptyState({
  icon = 'spark',
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center border-2 border-dashed border-ink/25 bg-mist px-5 py-10 text-center">
      <span className="flex h-14 w-14 items-center justify-center border-2 border-ink bg-white text-ink shadow-[3px_3px_0_#0b1324]">
        <DashIcon name={icon} size={24} />
      </span>
      <h2 className="mt-4 text-[17px] font-extrabold text-ink">{title}</h2>
      <p className="mt-1.5 max-w-[420px] text-[14px] leading-relaxed text-ink/65">
        {description}
      </p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}
