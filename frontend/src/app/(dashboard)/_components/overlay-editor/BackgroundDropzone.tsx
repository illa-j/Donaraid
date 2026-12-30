'use client';

import { memo, useState, type ChangeEvent, type DragEvent } from 'react';
import { cx } from '@/shared/lib/cx';
import { saveMediaBlob } from '@/app/overlay/_lib/media-store';
import type { OverlayBackgroundSettings } from '@/app/overlay/_lib/scene-config';
import { DashIcon } from '../DashIcon';
import {
  MAX_VIDEO_BYTES,
  compressBackgroundImage,
  detectUploadKind,
  messageClass,
  releaseIdbMedia,
  type Message,
} from './editor-utils';

function BackgroundDropzoneInner({
  overlayId,
  background,
  updateBackground,
}: {
  readonly overlayId: string;
  readonly background: OverlayBackgroundSettings;
  readonly updateBackground: (
    patch: Partial<OverlayBackgroundSettings>,
  ) => void;
}) {
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [uploadMessage, setUploadMessage] = useState<Message | null>(null);

  const processBackgroundFile = async (file: File) => {
    setUploadMessage(null);
    setUploading(true);
    try {
      const kind = detectUploadKind(file);
      if (kind === 'image') {
        const dataUrl = await compressBackgroundImage(file);
        updateBackground({ mode: 'image', imageUrl: dataUrl });
        setUploadMessage({
          tone: 'ok',
          text: 'Background image uploaded and optimised for this browser.',
        });
        return;
      }
      if (kind === 'video') {
        if (file.size > MAX_VIDEO_BYTES) {
          throw new Error(
            'Video is larger than 40 MB. Use a shorter clip or paste an https:// video URL.',
          );
        }
        const id = await saveMediaBlob(file);
        const previous = background.videoUrl;
        updateBackground({ mode: 'video', videoUrl: `idb://${id}` });
        if (previous && previous !== `idb://${id}`) releaseIdbMedia(previous);
        setUploadMessage({
          tone: 'ok',
          text: 'Background video saved locally in this browser.',
        });
        return;
      }
      throw new Error(
        'Choose a PNG, JPEG, WebP image or an MP4, WebM, OGG video.',
      );
    } catch (error) {
      setUploadMessage({
        tone: 'error',
        text:
          error instanceof Error
            ? error.message
            : 'Could not use that file as a background.',
      });
    } finally {
      setUploading(false);
    }
  };

  const handleUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (file) void processBackgroundFile(file);
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    if (uploading) return;
    const file = event.dataTransfer.files?.[0];
    if (file) void processBackgroundFile(file);
  };

  return (
    <div
      className={cx(
        'mt-3 flex flex-col items-center gap-2 border-2 border-dashed p-4 text-center transition-colors',
        dragging ? 'border-[#0891b2] bg-[#eff8ff]' : 'border-ink/40 bg-mist',
      )}
      onDragEnter={(event) => {
        event.preventDefault();
        if (!uploading) setDragging(true);
      }}
      onDragOver={(event) => event.preventDefault()}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
    >
      <span
        className="flex h-10 w-10 items-center justify-center border-2 border-ink bg-white shadow-[2px_2px_0_#0b1324]"
        aria-hidden="true"
      >
        <DashIcon name="upload" size={18} />
      </span>
      <p className="text-[14px] font-extrabold text-ink">
        Upload your own image or video background
      </p>
      <p className="max-w-[500px] text-[13px] leading-relaxed text-ink/65">
        Drag &amp; drop a file here or pick one from your device. Images (PNG,
        JPEG, WebP up to 15 MB) are compressed to 1440 px and stored in this
        browser. Videos (MP4, WebM, OGG up to 40 MB) are stored locally in
        IndexedDB and play muted in a loop. Remote{' '}
        <code className="font-mono text-[11px]">https://</code> URLs work too.
      </p>
      <label className="dash-btn dash-btn--primary dash-btn--sm mt-1 cursor-pointer focus-within:outline focus-within:outline-[3px] focus-within:outline-offset-2 focus-within:outline-[#1d4ed8]">
        <DashIcon name="upload" size={14} />
        {uploading ? 'Preparing background…' : 'Choose image or video'}
        <input
          id={`overlay-bg-upload-${overlayId}`}
          type="file"
          accept="image/png,image/jpeg,image/webp,video/mp4,video/webm,video/ogg"
          className="sr-only"
          disabled={uploading}
          onChange={handleUpload}
        />
      </label>
      {uploadMessage ? (
        <p
          role={uploadMessage.tone === 'error' ? 'alert' : 'status'}
          className={cx(
            'mt-1 w-full text-left',
            messageClass(uploadMessage.tone),
          )}
        >
          {uploadMessage.text}
        </p>
      ) : null}
    </div>
  );
}

export const BackgroundDropzone = memo(BackgroundDropzoneInner);
