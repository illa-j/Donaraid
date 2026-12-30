import type { Metadata } from 'next';
import Link from 'next/link';
import { Logo } from '@/shared/components/layout/Logo';
import { ButtonLink } from '@/app/(marketing)/_components/ui/ButtonLink';
import { BoltFigure } from '@/app/(marketing)/_components/three/BoltFigure';

export const metadata: Metadata = {
  title: 'Page not found — Donaraid',
  description: 'The page you are looking for does not exist or has moved.',
};

export default function NotFound() {
  return (
    <main className="relative flex min-h-svh flex-col items-center justify-center overflow-hidden bg-ink px-5 py-16 text-center text-white">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 overflow-hidden"
      >
        <div className="absolute top-[-14rem] left-1/2 h-[34rem] w-[34rem] -translate-x-1/2 rounded-full bg-[radial-gradient(circle,rgba(62,242,200,0.16),rgba(59,130,246,0.1)_45%,transparent_70%)] blur-3xl" />
        <div className="hero-grid absolute inset-0 opacity-40" />
      </div>

      <div className="relative flex flex-col items-center">
        <Link
          href="/"
          className="inline-flex items-center"
          aria-label="Donaraid — home"
        >
          <Logo tone="light" priority />
        </Link>

        <BoltFigure
          variant="compact"
          greet={false}
          tilt
          clickClips={['wave', 'shrug', 'bow']}
          className="mt-8 h-[148px] w-[148px]"
          ariaLabel="Bolt, the 3D Donaraid robot — click to make it react"
        />

        <p className="mt-8 font-pixel text-[10px] tracking-[0.12em] text-mint uppercase">
          404
        </p>
        <h1 className="mt-4 font-pixel text-[clamp(1.2rem,3.2vw,2.2rem)] leading-[1.42] text-white">
          LOST IN THE <span className="text-gradient-bright">PIXELS?</span>
        </h1>
        <p className="mt-4 max-w-md text-[15px] leading-[1.75] text-white/65">
          The page you are looking for does not exist or has moved. Let&apos;s
          get you back to the stream.
        </p>
        <div className="mt-8">
          <ButtonLink href="/" variant="primary">
            Back to home
          </ButtonLink>
        </div>
      </div>
    </main>
  );
}
