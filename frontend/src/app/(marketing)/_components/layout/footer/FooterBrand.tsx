import { Logo } from '@/shared/components/layout/Logo';
import { SOCIAL_PROFILES } from '@/shared/lib/site';
import { PLATFORMS } from '../../data/navigation';

interface FooterBrandProps {
  readonly home?: boolean;
}

export function FooterBrand({ home = true }: FooterBrandProps) {
  return (
    <div className="max-w-[340px] lg:col-span-4">
      <a
        href={home ? '#top' : '/'}
        className="inline-flex items-center"
        aria-label={home ? 'Donaraid — back to top' : 'Donaraid — home'}
      >
        <Logo tone="light" />
      </a>

      <p className="mt-5 text-[14px] leading-relaxed text-white/55">
        Ready-made 3D characters and your own creations, performing for gifts on
        TikTok Live and YouTube Live — 24/7.
      </p>

      <div className="mt-5 flex flex-wrap gap-2">
        {PLATFORMS.map((platform) => (
          <span
            key={platform}
            className="inline-flex items-center gap-2 border border-white/15 px-2.5 py-1.5 text-[11px] font-bold tracking-wide text-white/70 uppercase"
          >
            <span className="h-1.5 w-1.5 bg-mint" aria-hidden="true" />
            {platform}
          </span>
        ))}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2">
        <span className="font-pixel text-[7px] tracking-[0.08em] text-white/55 uppercase">
          Social · soon
        </span>
        {SOCIAL_PROFILES.map((profile) =>
          profile.href ? (
            <a
              key={profile.label}
              href={profile.href}
              className="border border-white/15 px-2 py-1 text-[11px] font-bold text-white/75 transition-colors hover:border-mint hover:text-mint"
              rel="me noopener noreferrer"
              target="_blank"
            >
              {profile.label}
            </a>
          ) : (
            <span
              key={profile.label}
              className="border border-dashed border-white/15 px-2 py-1 text-[11px] font-bold text-white/45"
              title={`${profile.label} profile coming soon`}
            >
              {profile.label}
            </span>
          ),
        )}
      </div>
    </div>
  );
}
