'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { BackgroundUrlField } from './BackgroundUrlField';

export function ImageBackgroundControls({
  background,
  updateBackground,
  uploadedImage,
  imageUrlInvalid,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
  readonly uploadedImage: boolean;
  readonly imageUrlInvalid: boolean;
}) {
  return (
    <div className="mt-3 flex flex-col gap-3 border-2 border-ink/10 bg-mist p-3">
      <div className="flex flex-wrap items-center gap-2">
        {uploadedImage ? (
          <span className="dash-badge dash-badge--success">
            Uploaded image active
          </span>
        ) : null}
        {background.imageUrl ? (
          <button
            type="button"
            className="dash-btn dash-btn--danger dash-btn--sm"
            onClick={() => updateBackground({ imageUrl: '' })}
          >
            Remove image
          </button>
        ) : (
          <p className="text-[12px] font-semibold text-ink/65">
            No image selected yet — upload a file above or paste an https://
            image URL below.
          </p>
        )}
      </div>
      <BackgroundUrlField
        id="overlay-bg-url"
        label="Image URL"
        value={uploadedImage ? '' : background.imageUrl}
        maxLength={2048}
        placeholder={
          uploadedImage
            ? 'Uploaded image active — paste an https:// URL to replace it'
            : 'https://example.com/backdrop.jpg'
        }
        invalid={imageUrlInvalid}
        errorText="Use an https:// URL — browsers block insecure http images on this page."
        hint="Remote images must use https://. Leave empty to rely on your uploaded file."
        onChange={(imageUrl) => updateBackground({ imageUrl })}
      />
      <div className="sm:max-w-[220px]">
        <label htmlFor="overlay-bg-fit" className="dash-label">
          Image fit
        </label>
        <select
          id="overlay-bg-fit"
          className="dash-select"
          value={background.imageFit}
          onChange={(event) =>
            updateBackground({
              imageFit: event.target.value === 'contain' ? 'contain' : 'cover',
            })
          }
        >
          <option value="cover">Cover (fill scene)</option>
          <option value="contain">Contain (show all)</option>
        </select>
      </div>
    </div>
  );
}
