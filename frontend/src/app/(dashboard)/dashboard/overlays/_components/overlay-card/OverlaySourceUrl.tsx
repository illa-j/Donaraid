'use client';

import Link from 'next/link';
import { DashIcon } from '../../../../_components/DashIcon';

export function OverlaySourceUrl({
  url,
  token,
  onCopy,
}: {
  readonly url: string;
  readonly token: string;
  readonly onCopy: () => void;
}) {
  return (
    <div className="mt-4">
      <p className="dash-label">OBS browser source URL</p>
      <div className="flex min-w-0 flex-col gap-2 sm:flex-row sm:items-start">
        <code
          tabIndex={0}
          className="min-w-0 flex-1 overflow-x-auto border-2 border-ink/20 bg-mist px-3 py-2 font-mono text-[12px] leading-relaxed break-all text-ink/80 select-all"
        >
          {url}
        </code>
        <div className="flex flex-none flex-wrap gap-2">
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={onCopy}
          >
            <DashIcon name="external" size={14} />
            Copy URL
          </button>
          <Link
            href={`/overlay/${token}`}
            target="_blank"
            rel="noreferrer"
            className="dash-btn dash-btn--mint dash-btn--sm"
          >
            <DashIcon name="arrow-right" size={14} />
            Open preview
          </Link>
        </div>
      </div>
      <p className="mt-2 text-[11px] leading-relaxed text-ink/65">
        Keep this URL private. Rotating the token immediately replaces the old
        browser source URL.
      </p>
    </div>
  );
}
