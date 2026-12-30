'use client';

import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { BackgroundUrlField } from './BackgroundUrlField';

export function VideoBackgroundControls({
  background,
  updateBackground,
  uploadedVideo,
  videoUrlInvalid,
  handleRemoveVideo,
}: {
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
  readonly uploadedVideo: boolean;
  readonly videoUrlInvalid: boolean;
  readonly handleRemoveVideo: () => void;
}) {
  return (
    <div className="mt-3 flex flex-col gap-3 border-2 border-ink/10 bg-mist p-3">
      <div className="flex flex-wrap items-center gap-2">
        {uploadedVideo ? (
          <span className="dash-badge dash-badge--success">
            Uploaded video active
          </span>
        ) : null}
        {background.videoUrl ? (
          <button
            type="button"
            className="dash-btn dash-btn--danger dash-btn--sm"
            onClick={handleRemoveVideo}
          >
            Remove video
          </button>
        ) : (
          <p className="text-[12px] font-semibold text-ink/65">
            No video selected yet — upload a file above or paste an https://
            video URL below.
          </p>
        )}
      </div>
      <BackgroundUrlField
        id="overlay-bg-video-url"
        label="Video URL"
        value={uploadedVideo ? '' : background.videoUrl}
        maxLength={2048}
        placeholder={
          uploadedVideo
            ? 'Uploaded video active — paste an https:// MP4/WebM URL to replace it'
            : 'https://example.com/backdrop.mp4'
        }
        invalid={videoUrlInvalid}
        errorText="Use an https:// URL — browsers block insecure http videos on this page."
        hint="Direct link to an MP4, WebM or OGG file that allows hotlinking. Videos are always muted and start automatically."
        onChange={(videoUrl) => updateBackground({ videoUrl })}
      />
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor="overlay-bg-video-fit" className="dash-label">
            Video fit
          </label>
          <select
            id="overlay-bg-video-fit"
            className="dash-select"
            value={background.videoFit}
            onChange={(event) =>
              updateBackground({
                videoFit:
                  event.target.value === 'contain' ? 'contain' : 'cover',
              })
            }
          >
            <option value="cover">Cover (fill scene)</option>
            <option value="contain">Contain (show all)</option>
          </select>
        </div>
        <label className="flex cursor-pointer items-center gap-2.5 self-end border-2 border-ink/15 bg-white px-3 py-2.5 text-[13px] font-bold text-ink">
          <input
            type="checkbox"
            checked={background.videoLoop}
            onChange={(event) =>
              updateBackground({ videoLoop: event.target.checked })
            }
            className="h-4 w-4 accent-[#0b1324]"
          />
          Loop video
        </label>
      </div>
      <p className="text-[13px] leading-relaxed text-ink/65">
        Keep clips short (5–15 s) for smooth OBS playback. Uploaded videos are
        stored in this browser&apos;s IndexedDB and are not included in JSON
        export — use an https:// link to move a video between browsers.
      </p>
    </div>
  );
}
