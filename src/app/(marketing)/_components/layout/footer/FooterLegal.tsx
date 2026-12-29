// Static copyright year: the landing is fully prerendered (Cache Components),
// so reading `new Date()` during render is not allowed.
import {
  AUTHOR_NAME,
  AUTHOR_PATH,
  SITE_UPDATED_LABEL,
} from '@/shared/lib/site';

const COPYRIGHT_YEAR = 2026;

export function FooterLegal() {
  return (
    <div className="mt-12 flex flex-col gap-3 border-t border-white/10 pt-6 text-[12px] font-medium text-white/55 sm:flex-row sm:items-center sm:justify-between">
      <p>
        © {COPYRIGHT_YEAR} Donaraid. Built by{' '}
        <a
          href={AUTHOR_PATH}
          className="font-semibold text-white/75 underline decoration-white/30 underline-offset-4 transition-colors hover:text-white"
        >
          {AUTHOR_NAME}
        </a>
        . Last updated {SITE_UPDATED_LABEL}.
      </p>
      <p className="font-pixel text-[8px] tracking-[0.08em] text-white/55 uppercase">
        Painted pixel by pixel
      </p>
    </div>
  );
}
