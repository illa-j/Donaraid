import { memo } from 'react';
import Image from 'next/image';
import { cx } from '@/shared/lib/cx';

interface LogoProps {
  readonly tone?: 'dark' | 'light';
  readonly priority?: boolean;
  readonly className?: string;
  readonly wordmarkClassName?: string;
}

/**
 * Brand lockup: the 3D Bolt app icon in an ink tile + pixel wordmark.
 * `tone="dark"` renders for light backgrounds, `tone="light"` for dark ones.
 */
export const Logo = memo(function Logo({
  tone = 'dark',
  priority = false,
  className,
  wordmarkClassName,
}: LogoProps) {
  const light = tone === 'light';

  return (
    <span className={cx('inline-flex items-center gap-2.5', className)}>
      <span
        className={cx(
          'block h-8 w-8 shrink-0 overflow-hidden border-2 bg-ink shadow-[2px_2px_0_#3ef2c8]',
          light ? 'border-white/20' : 'border-ink',
        )}
      >
        <Image
          src="/icons/icon-64.png"
          alt=""
          aria-hidden="true"
          width={64}
          height={64}
          sizes="32px"
          priority={priority}
          fetchPriority={priority ? 'high' : undefined}
          draggable={false}
          className="h-full w-full object-cover"
        />
      </span>

      <span
        className={cx(
          'font-pixel text-[13px] leading-none',
          light ? 'text-white' : 'text-ink',
          wordmarkClassName,
        )}
      >
        DONARAID
      </span>
    </span>
  );
});
