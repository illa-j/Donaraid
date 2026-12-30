'use client';

import { memo, useState, type ChangeEvent } from 'react';
import {
  createDefaultOverlaySettings,
  type OverlaySettings,
} from '@/app/overlay/_lib/scene-config';
import { parseImportedOverlayScene } from '@/app/overlay/_lib/scene-import';
import {
  getOverlaySettings,
  updateOverlaySettingsWith,
} from '../../_lib/overlay-settings-store';
import { DashIcon } from '../DashIcon';
import { InlineConfirm } from '../InlineConfirm';
import { messageClass, releaseIdbMedia, type Message } from './editor-utils';

function AdvancedSectionInner({
  overlayId,
  overlayToken,
  customCss,
  onCustomCssChange,
}: {
  readonly overlayId: string;
  readonly overlayToken: string;
  readonly customCss: string;
  readonly onCustomCssChange: (value: string) => void;
}) {
  const [advancedMessage, setAdvancedMessage] = useState<Message | null>(null);

  const handleExport = () => {
    const settings = getOverlaySettings(overlayId, overlayToken);
    const background = settings.background;
    const skippedUploadedVideo = background.videoUrl.startsWith('idb://');
    const exportable: OverlaySettings = skippedUploadedVideo
      ? { ...settings, background: { ...background, videoUrl: '' } }
      : settings;
    const blob = new Blob([JSON.stringify(exportable, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `donaraid-scene-${overlayToken.slice(0, 8)}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    setAdvancedMessage({
      tone: 'ok',
      text: skippedUploadedVideo
        ? 'Scene config downloaded. The locally uploaded video was skipped — re-upload it after importing.'
        : 'Scene config downloaded as JSON.',
    });
  };

  const handleImport = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setAdvancedMessage(null);
    try {
      if (file.size > 200_000) {
        throw new Error('Config file is too large (max 200 KB).');
      }
      const result = parseImportedOverlayScene(await file.text());
      if (!result.ok) {
        setAdvancedMessage({ tone: 'error', text: result.error });
        return;
      }
      updateOverlaySettingsWith(overlayId, () => result.settings);
      setAdvancedMessage({ tone: 'ok', text: 'Scene config imported.' });
    } catch (error) {
      setAdvancedMessage({
        tone: 'error',
        text:
          error instanceof Error
            ? error.message
            : 'Could not import that scene config.',
      });
    }
  };

  const handleReset = () => {
    const settings = getOverlaySettings(overlayId, overlayToken);
    releaseIdbMedia(settings.background.videoUrl);
    updateOverlaySettingsWith(overlayId, () => createDefaultOverlaySettings());
    setAdvancedMessage({
      tone: 'ok',
      text: 'Scene reset to transparent defaults.',
    });
  };

  return (
    <details className="border-2 border-dashed border-ink/25 bg-mist p-4">
      <summary className="cursor-pointer text-[14px] font-extrabold text-ink">
        Advanced · custom CSS, import &amp; export, reset
      </summary>
      <div className="mt-4 flex flex-col gap-4">
        <p className="text-[13px] leading-relaxed text-ink/65">
          <strong className="font-extrabold text-ink">What it is:</strong> the
          escape hatch for this scene. Custom CSS styles the overlay page itself
          (and only the overlay, not this dashboard). Export / import moves a
          look between browsers as JSON; Reset returns a clean transparent
          scene. When you are done, send a test event from Live studio to see
          the result.
        </p>
        <div>
          <label htmlFor="overlay-custom-css" className="dash-label">
            Custom CSS
          </label>
          <textarea
            id="overlay-custom-css"
            className="dash-textarea font-mono text-[12px]"
            rows={6}
            maxLength={4000}
            spellCheck={false}
            value={customCss}
            placeholder={
              '.obs-bubble {\n  transform: rotate(-1.5deg);\n}\n.obs-bubble__line {\n  letter-spacing: -0.01em;\n}'
            }
            onChange={(event) => onCustomCssChange(event.target.value)}
          />
          <p className="mt-1.5 text-[13px] leading-relaxed text-ink/65">
            Applies only inside the overlay page (and its preview iframe). Handy
            hooks: <code>.obs-bubble</code>, <code>.obs-bubble__line</code>,{' '}
            <code>.obs-bubble__meta</code>, <code>.obs-character-3d</code>,{' '}
            <code>.obs-chip</code>, <code>.obs-bg</code>,{' '}
            <code>.obs-fx-layer</code>; variables <code>--obs-accent</code> and{' '}
            <code>--obs-unit</code>. {customCss.length}/4000
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 border-t-2 border-dashed border-ink/10 pt-4">
          <button
            type="button"
            className="dash-btn dash-btn--secondary dash-btn--sm"
            onClick={handleExport}
          >
            <DashIcon name="upload" size={14} />
            Export JSON
          </button>
          <label
            htmlFor={`overlay-import-${overlayId}`}
            className="dash-btn dash-btn--secondary dash-btn--sm cursor-pointer"
          >
            <DashIcon name="image" size={14} />
            Import JSON
          </label>
          <input
            id={`overlay-import-${overlayId}`}
            type="file"
            accept="application/json,.json"
            className="sr-only"
            onChange={handleImport}
          />
          <span className="ml-auto">
            <InlineConfirm
              label="Reset scene"
              confirmLabel="Reset scene"
              onConfirm={handleReset}
            />
          </span>
        </div>
        {advancedMessage ? (
          <p
            role={advancedMessage.tone === 'error' ? 'alert' : 'status'}
            className={messageClass(advancedMessage.tone)}
          >
            {advancedMessage.text}
          </p>
        ) : null}
        <p className="text-[13px] leading-relaxed text-ink/65">
          Scene config is stored only in this browser. Export/import lets you
          move or back up a look without any server.
        </p>
      </div>
    </details>
  );
}

export const AdvancedSection = memo(AdvancedSectionInner);
