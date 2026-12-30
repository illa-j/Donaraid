'use client';

import { memo } from 'react';
import { cx } from '@/shared/lib/cx';
import { CHECKER_STYLE } from '@/app/overlay/_lib/scene-config';
import type { RefObject } from 'react';
import { PREVIEW_ASPECTS, type PreviewAspect } from './editor-utils';

function EditorPreviewAsideInner({
  overlayToken,
  aspect,
  setAspect,
  previewCollapsed,
  setPreviewCollapsed,
  frameClass,
  previewFrameRef,
}: {
  readonly overlayToken: string;
  readonly aspect: PreviewAspect;
  readonly setAspect: (aspect: PreviewAspect) => void;
  readonly previewCollapsed: boolean;
  readonly setPreviewCollapsed: (updater: (value: boolean) => boolean) => void;
  readonly frameClass: string | undefined;
  readonly previewFrameRef: RefObject<HTMLIFrameElement | null>;
}) {
  return (
    <aside
      aria-label="Overlay preview"
      className={cx(
        'sticky top-[64px] z-20 order-1 border-b-2 border-ink bg-mist p-3 shadow-[0_3px_0_rgba(11,19,36,0.12)] sm:p-4 md:order-2 md:flex-none md:border-b-0 md:border-l-2 md:p-4 md:shadow-none xl:p-5',
        aspect === '16:9'
          ? 'md:w-[300px] xl:w-[380px] 2xl:w-[460px]'
          : 'md:w-[260px] xl:w-[340px] 2xl:w-[400px]',
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div
          role="group"
          aria-label="Preview aspect ratio"
          className={cx(
            'inline-flex border-2 border-ink bg-white',
            previewCollapsed && 'hidden md:inline-flex',
          )}
        >
          {PREVIEW_ASPECTS.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={aspect === item.id}
              title={
                item.id === '9:16'
                  ? 'Portrait stream canvas — e.g. 1080 × 1920'
                  : item.id === '16:9'
                    ? 'Landscape stream canvas — e.g. 1920 × 1080'
                    : 'Square canvas — e.g. 1080 × 1080'
              }
              onClick={() => setAspect(item.id)}
              className={cx(
                'px-2 py-1.5 font-mono text-[11px] font-extrabold transition-colors sm:px-2.5 sm:text-[12px]',
                aspect === item.id
                  ? 'bg-ink text-white'
                  : 'bg-white text-ink hover:bg-mist',
              )}
            >
              {item.label}
            </button>
          ))}
        </div>
        <span className="md:hidden">
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            aria-expanded={!previewCollapsed}
            onClick={() => setPreviewCollapsed((value) => !value)}
          >
            {previewCollapsed ? 'Show preview' : 'Hide preview'}
          </button>
        </span>
      </div>

      <div
        className={cx(
          'mt-2 justify-center sm:mt-3',
          previewCollapsed ? 'hidden md:flex' : 'flex',
        )}
      >
        <div
          className={cx(
            'relative overflow-hidden border-2 border-ink shadow-[4px_4px_0_#0b1324]',
            frameClass,
          )}
          style={CHECKER_STYLE}
        >
          <iframe
            ref={previewFrameRef}
            src={`/overlay/${overlayToken}`}
            title="Live overlay preview"
            tabIndex={-1}
            className="pointer-events-none absolute inset-0 h-full w-full border-0"
          />
        </div>
      </div>

      <p className="mt-2 hidden text-center text-[12px] font-semibold text-ink/65 md:block xl:mt-3">
        Live preview · saved automatically
      </p>
      <p className="mt-1 hidden text-center text-[12px] leading-relaxed font-medium text-ink/65 xl:block">
        9:16 — vertical stream · 16:9 — horizontal stream · 1:1 — square canvas.
        This iframe runs the real overlay page, so transparent backgrounds show
        the checkerboard here and stay transparent in OBS.
      </p>
    </aside>
  );
}

export const EditorPreviewAside = memo(EditorPreviewAsideInner);
