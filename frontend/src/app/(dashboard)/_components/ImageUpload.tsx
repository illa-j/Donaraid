'use client';

import Image from 'next/image';
import { useId, useRef, useState, type ChangeEvent } from 'react';
import { DashIcon } from './DashIcon';

interface ImageUploadProps {
  readonly value: string | null;
  readonly onChange: (value: string | null) => void;
  /** Receives the original validated file (or null when removed). */
  readonly onFileChange?: (file: File | null) => void;
  readonly label?: string;
  readonly hint?: string;
  readonly required?: boolean;
}

const MAX_FILE_BYTES = 10 * 1024 * 1024;
const MAX_DIMENSION = 640;
const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

function resizeImage(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const objectUrl = URL.createObjectURL(file);
    const image = new window.Image();
    image.onload = () => {
      try {
        const scale = Math.min(
          1,
          MAX_DIMENSION / Math.max(image.naturalWidth, image.naturalHeight),
        );
        const width = Math.max(1, Math.round(image.naturalWidth * scale));
        const height = Math.max(1, Math.round(image.naturalHeight * scale));
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const context = canvas.getContext('2d');
        if (!context) {
          reject(new Error('Canvas is not available in this browser.'));
          return;
        }
        context.fillStyle = '#ffffff';
        context.fillRect(0, 0, width, height);
        context.drawImage(image, 0, 0, width, height);
        resolve(canvas.toDataURL('image/jpeg', 0.82));
      } catch {
        reject(new Error('Could not process that image.'));
      } finally {
        URL.revokeObjectURL(objectUrl);
      }
    };
    image.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error('Could not read that image.'));
    };
    image.src = objectUrl;
  });
}

/** Photo picker: validates the original file and keeps a resized local preview. */
export function ImageUpload({
  value,
  onChange,
  onFileChange,
  label = 'Reference photo',
  hint = 'PNG, JPG or WebP up to 10 MB. The photo is resized in your browser.',
  required = false,
}: ImageUploadProps) {
  const inputId = useId();
  const hintId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setError(null);

    if (!ACCEPTED_TYPES.includes(file.type)) {
      setError('Use a PNG, JPG or WebP image.');
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError('That image is larger than 10 MB. Pick a smaller file.');
      return;
    }

    setBusy(true);
    try {
      const dataUrl = await resizeImage(file);
      onChange(dataUrl);
      onFileChange?.(file);
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : 'Could not read image.',
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <label htmlFor={inputId} className="dash-label">
        {label}
        {required ? <span aria-hidden="true"> *</span> : null}
      </label>
      <div className="flex flex-col gap-3 border-2 border-dashed border-ink/30 bg-mist p-3 sm:flex-row sm:items-center">
        <div className="flex h-[88px] w-[88px] flex-none items-center justify-center overflow-hidden border-2 border-ink bg-white">
          {value ? (
            <Image
              src={value}
              alt="Uploaded reference preview"
              width={88}
              height={88}
              unoptimized
              className="h-full w-full object-cover"
            />
          ) : (
            <DashIcon name="image" size={28} className="text-ink/40" />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <input
            ref={inputRef}
            id={inputId}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="sr-only"
            onChange={handleFile}
            disabled={busy}
            aria-required={required}
            aria-describedby={hintId}
          />
          <div className="flex flex-wrap items-center gap-2">
            <label
              htmlFor={inputId}
              className="dash-btn dash-btn--secondary dash-btn--sm cursor-pointer"
            >
              <DashIcon name="upload" size={15} />
              {busy ? 'Processing…' : value ? 'Replace photo' : 'Upload photo'}
            </label>
            {value ? (
              <button
                type="button"
                className="dash-btn dash-btn--ghost dash-btn--sm"
                onClick={() => {
                  setError(null);
                  onChange(null);
                  onFileChange?.(null);
                  inputRef.current?.focus();
                }}
              >
                Remove
              </button>
            ) : null}
          </div>
          <p
            id={hintId}
            className={
              error
                ? 'mt-2 text-[12px] font-semibold text-[#a3123d]'
                : 'mt-2 text-[12px] leading-relaxed text-ink/65'
            }
            role={error ? 'alert' : undefined}
          >
            {error ?? hint}
          </p>
        </div>
      </div>
    </div>
  );
}
