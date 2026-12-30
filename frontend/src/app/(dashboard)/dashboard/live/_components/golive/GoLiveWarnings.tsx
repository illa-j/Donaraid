'use client';

import Link from 'next/link';

export function GoLiveWarnings({
  hasChannels,
  hasOverlays,
}: {
  readonly hasChannels: boolean;
  readonly hasOverlays: boolean;
}) {
  return (
    <>
      {!hasChannels ? (
        <div className="mt-4 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2.5 text-[13px] font-semibold text-[#92400e]">
          No active channel.{' '}
          <Link
            href="/dashboard/channels"
            className="font-extrabold underline underline-offset-2"
          >
            Connect a channel
          </Link>{' '}
          first.
        </div>
      ) : null}
      {!hasOverlays ? (
        <div className="mt-4 border-2 border-[#b45309] bg-[#fffbeb] px-3 py-2.5 text-[13px] font-semibold text-[#92400e]">
          No active overlay.{' '}
          <Link
            href="/dashboard/overlays"
            className="font-extrabold underline underline-offset-2"
          >
            Create an overlay
          </Link>{' '}
          first.
        </div>
      ) : null}
    </>
  );
}
