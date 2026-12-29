import Image from 'next/image';

interface BoltFallbackProps {
  readonly className?: string;
  /** Eager-load and prioritise the image (hero LCP candidate). */
  readonly priority?: boolean;
}

/**
 * Static cutout of Bolt shown while the 3D engine loads or when WebGL is
 * unavailable. Dependency-free: just a small WebP.
 */
export function BoltFallback({
  className,
  priority = false,
}: BoltFallbackProps) {
  return (
    <Image
      src="/characters/bolt-cutout.webp"
      alt=""
      aria-hidden="true"
      width={415}
      height={520}
      sizes="(min-width: 1024px) 250px, (min-width: 640px) 210px, 170px"
      draggable={false}
      loading={priority ? 'eager' : 'lazy'}
      fetchPriority={priority ? 'high' : 'auto'}
      className={className}
    />
  );
}
