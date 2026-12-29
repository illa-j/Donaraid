import type { ReactNode } from 'react';
import { cx } from '@/shared/lib/cx';
import { Paint } from './Paint';

interface SectionHeadingProps {
  readonly id: string;
  readonly index: string;
  readonly eyebrow: string;
  readonly title: ReactNode;
  readonly description?: ReactNode;
  readonly tone?: 'light' | 'dark';
  readonly align?: 'left' | 'center';
  readonly className?: string;
  readonly titleClassName?: string;
}

/**
 * Section eyebrow + pixel heading + lede. Each element is wrapped in <Paint>
 * so it gets repainted by the little robot as it scrolls into view.
 */
export function SectionHeading({
  id,
  index,
  eyebrow,
  title,
  description,
  tone = 'light',
  align = 'left',
  className,
  titleClassName,
}: SectionHeadingProps) {
  const dark = tone === 'dark';
  const centered = align === 'center';

  return (
    <div className={cx(centered && 'mx-auto text-center', className)}>
      <Paint
        tone={tone}
        as="p"
        className={cx(
          'font-pixel text-[9px] leading-none tracking-[0.12em] uppercase md:text-[10px]',
          dark ? 'text-white/75' : 'text-ink/70',
        )}
      >
        <span className={dark ? 'text-gradient-bright' : 'text-gradient'}>
          [{index}]
        </span>{' '}
        {eyebrow}
      </Paint>

      <Paint
        tone={tone}
        as="h2"
        id={id}
        delay={90}
        className={cx(
          'mt-5 font-pixel text-[clamp(1.15rem,2.8vw,2.25rem)] leading-[1.42]',
          dark ? 'text-white' : 'text-ink',
          titleClassName,
        )}
      >
        {title}
      </Paint>

      {description ? (
        <Paint
          tone={tone}
          as="p"
          delay={170}
          className={cx(
            'mt-5 max-w-[580px] text-[16px] leading-[1.75] md:text-[17px]',
            centered && 'mx-auto',
            dark ? 'text-white/70' : 'text-ink/70',
          )}
        >
          {description}
        </Paint>
      ) : null}
    </div>
  );
}
