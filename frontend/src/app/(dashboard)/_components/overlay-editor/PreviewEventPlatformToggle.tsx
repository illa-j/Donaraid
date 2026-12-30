'use client';

import { cx } from '@/shared/lib/cx';
import { PLATFORMS, PLATFORM_LABELS } from '../../_lib/live';
import type { Character, LivePlatform } from '../../_lib/types';

export function PreviewEventPlatformToggle({
  previewPlatform,
  character,
  setPreviewPlatform,
  onClearNotice,
}: {
  readonly previewPlatform: LivePlatform;
  readonly character: Character | undefined;
  readonly setPreviewPlatform: (platform: LivePlatform) => void;
  readonly onClearNotice: () => void;
}) {
  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
      <div
        role="group"
        aria-label="Preview event platform"
        className="inline-flex border-2 border-ink bg-white"
      >
        {PLATFORMS.map((item) => (
          <button
            key={item}
            type="button"
            aria-pressed={previewPlatform === item}
            onClick={() => {
              setPreviewPlatform(item);
              onClearNotice();
            }}
            className={cx(
              'px-3 py-1.5 text-[12px] font-extrabold transition-colors',
              previewPlatform === item
                ? 'bg-ink text-white'
                : 'bg-white text-ink hover:bg-mist',
            )}
          >
            {PLATFORM_LABELS[item]}
          </button>
        ))}
      </div>
      <p className="text-[12px] font-semibold text-ink/65">
        Matches enabled triggers for {character?.name ?? 'this character'} on{' '}
        {PLATFORM_LABELS[previewPlatform]}.
      </p>
    </div>
  );
}
