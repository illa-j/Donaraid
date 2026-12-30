'use client';

import { useState, type ReactNode } from 'react';
import { cx } from '@/shared/lib/cx';
import { DashIcon } from './DashIcon';

interface HelpCardProps {
  readonly title: string;
  readonly eyebrow?: string;
  readonly children: ReactNode;
  readonly className?: string;
}

/**
 * Inline, visible help panel explaining what a page/block does and how to use
 * it. On phones/tablets it collapses to a compact header with a Show guide
 * toggle; on desktop (lg+) the full guide is always visible.
 */
export function HelpCard({
  title,
  eyebrow = 'Quick guide',
  children,
  className,
}: HelpCardProps) {
  const [open, setOpen] = useState(false);
  return (
    <div
      className={cx(
        'border-2 border-ink/20 bg-white p-4 shadow-[2px_2px_0_rgba(11,19,36,0.12)] sm:p-5',
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <span
          className="flex h-9 w-9 flex-none items-center justify-center border-2 border-ink bg-coin"
          aria-hidden="true"
        >
          <DashIcon name="spark" size={17} />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="font-pixel text-[8px] tracking-[0.1em] text-ink/65 uppercase">
                {eyebrow}
              </p>
              <h2 className="mt-1.5 text-[16px] font-extrabold text-ink">
                {title}
              </h2>
            </div>
            <span className="lg:hidden">
              <button
                type="button"
                className="dash-btn dash-btn--secondary dash-btn--sm"
                aria-expanded={open}
                onClick={() => setOpen((value) => !value)}
              >
                {open ? 'Hide guide' : 'Show guide'}
              </button>
            </span>
          </div>
          <div
            className={cx(
              'mt-2 text-[13px] leading-relaxed text-ink/70',
              !open && 'hidden lg:block',
            )}
          >
            {children}
          </div>
        </div>
      </div>
    </div>
  );
}
