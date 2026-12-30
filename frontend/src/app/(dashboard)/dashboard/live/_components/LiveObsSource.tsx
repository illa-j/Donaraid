'use client';

import Link from 'next/link';
import { useState } from 'react';
import { DashIcon } from '../../../_components/DashIcon';

export function LiveObsSource({
  url,
  token,
}: {
  readonly url: string;
  readonly token: string;
}) {
  const [copyMessage, setCopyMessage] = useState<string | null>(null);

  const copyUrl = async () => {
    setCopyMessage(null);
    try {
      await navigator.clipboard.writeText(url);
      setCopyMessage('Browser source URL copied.');
    } catch {
      setCopyMessage(
        'Could not access the clipboard — select and copy the URL manually.',
      );
    }
  };

  return (
    <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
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
            onClick={() => void copyUrl()}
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
      {copyMessage ? (
        <p role="status" className="mt-2 text-[12px] font-semibold text-ink/70">
          {copyMessage}
        </p>
      ) : null}
    </div>
  );
}
