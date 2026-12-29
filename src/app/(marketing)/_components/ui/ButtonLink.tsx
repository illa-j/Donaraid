import Link from 'next/link';
import type { AnchorHTMLAttributes, ReactNode } from 'react';
import { cx } from '@/shared/lib/cx';

type ButtonVariant = 'primary' | 'secondary';
type ButtonSize = 'md' | 'sm';

interface ButtonLinkProps extends Omit<
  AnchorHTMLAttributes<HTMLAnchorElement>,
  'href'
> {
  readonly href: string;
  readonly variant?: ButtonVariant;
  readonly size?: ButtonSize;
  readonly prefetch?: boolean;
  readonly children: ReactNode;
}

/**
 * Shared arcade button/link. Internal routes get client-side navigation;
 * hashes (`#demo`) and external URLs stay native anchors so in-page scrolling
 * and mailto links keep their behaviour.
 */
export function ButtonLink({
  href,
  variant = 'primary',
  size = 'md',
  prefetch,
  className,
  children,
  ...rest
}: ButtonLinkProps) {
  const classes = cx(
    'btn',
    variant === 'primary' ? 'btn-primary' : 'btn-secondary',
    size === 'sm' && 'btn-sm',
    className,
  );

  if (href.startsWith('/')) {
    return (
      <Link href={href} prefetch={prefetch} className={classes} {...rest}>
        {children}
      </Link>
    );
  }

  return (
    <a href={href} className={classes} {...rest}>
      {children}
    </a>
  );
}
