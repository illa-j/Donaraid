import type { CSSProperties } from 'react';
import { deleteMediaBlob } from '@/app/overlay/_lib/media-store';
import {
  CHECKER_STYLE,
  EVENT_EFFECT_OPTIONS,
  backgroundStyleFor,
  type EventEffectId,
  type OverlayBackgroundMode,
  type SceneTheme,
} from '@/app/overlay/_lib/scene-config';

export type PreviewAspect = '9:16' | '16:9' | '1:1';
export type MessageTone = 'ok' | 'error';

export interface Message {
  readonly tone: MessageTone;
  readonly text: string;
}

export const PREVIEW_ASPECTS: readonly {
  readonly id: PreviewAspect;
  readonly label: string;
  readonly frameClass: string;
}[] = [
  {
    id: '9:16',
    label: '9:16',
    frameClass:
      'aspect-[9/16] h-[min(38vh,320px)] sm:h-[min(40vh,340px)] md:h-[min(360px,48vh)] lg:h-[min(400px,50vh)] xl:h-[min(380px,52vh)] 2xl:h-[min(480px,56vh)]',
  },
  {
    id: '16:9',
    label: '16:9',
    frameClass: 'aspect-video w-full max-w-[520px] md:max-w-none',
  },
  {
    id: '1:1',
    label: '1:1',
    frameClass:
      'aspect-square h-[min(34vh,260px)] md:h-[220px] xl:h-[min(280px,46vh)] 2xl:h-[min(340px,48vh)]',
  },
];

export const CUSTOM_BG_MODES: readonly {
  readonly id: Extract<
    OverlayBackgroundMode,
    'solid' | 'gradient' | 'image' | 'video'
  >;
  readonly label: string;
}[] = [
  { id: 'solid', label: 'Solid color' },
  { id: 'gradient', label: 'Gradient' },
  { id: 'image', label: 'Image' },
  { id: 'video', label: 'Video' },
];

export const MAX_VIDEO_BYTES = 40 * 1024 * 1024;

export function detectUploadKind(file: File): 'image' | 'video' | null {
  const typeMatchesImage = /^image\/(png|jpeg|webp)$/i.test(file.type);
  const typeMatchesVideo = /^video\/(mp4|webm|ogg)$/i.test(file.type);
  if (typeMatchesImage || /\.(png|jpe?g|webp)$/i.test(file.name)) {
    return 'image';
  }
  if (typeMatchesVideo || /\.(mp4|webm|ogg)$/i.test(file.name)) {
    return 'video';
  }
  return null;
}

export function createPreviewEventId(): string {
  return `preview_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}

export function idbMediaId(url: string): string | null {
  return url.startsWith('idb://') ? url.slice('idb://'.length) : null;
}

export function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') resolve(reader.result);
      else reject(new Error('Could not read that file.'));
    };
    reader.onerror = () => reject(new Error('Could not read that file.'));
    reader.readAsDataURL(file);
  });
}

export function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error('Could not decode that image.'));
    image.src = src;
  });
}

export async function compressBackgroundImage(file: File): Promise<string> {
  if (!/^image\/(png|jpeg|webp)$/i.test(file.type)) {
    throw new Error('Choose a PNG, JPEG or WebP image.');
  }
  if (file.size > 15 * 1024 * 1024) {
    throw new Error('Image is larger than 15 MB. Pick a smaller file.');
  }
  const dataUrl = await readFileAsDataUrl(file);
  const image = await loadImage(dataUrl);
  const maxDim = 1440;
  const scale = Math.min(
    1,
    maxDim / Math.max(image.naturalWidth || 1, image.naturalHeight || 1),
  );
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round((image.naturalWidth || 1) * scale));
  canvas.height = Math.max(1, Math.round((image.naturalHeight || 1) * scale));
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Could not prepare that image.');
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  const compressed = canvas.toDataURL('image/webp', 0.84);
  if (compressed.length > 1_500_000) {
    throw new Error(
      'Compressed image is still too large to store locally. Try a simpler picture or paste an https:// URL.',
    );
  }
  return compressed;
}

export function themeSwatchStyle(theme: SceneTheme): CSSProperties {
  if (theme.background.mode === 'transparent') return CHECKER_STYLE;
  const style = backgroundStyleFor(theme.background);
  return Object.keys(style).length > 0 ? style : CHECKER_STYLE;
}

export function messageClass(tone: MessageTone): string {
  return tone === 'error'
    ? 'border-2 border-[#c9184a] bg-[#fff1f2] px-3 py-2 text-[12px] font-semibold text-[#a3123d]'
    : 'border-2 border-[#0891b2] bg-[#eff8ff] px-3 py-2 text-[12px] font-semibold text-[#075985]';
}

export const REACTION_EFFECT_CHOICES = EVENT_EFFECT_OPTIONS.filter(
  (option) => option.id !== 'none',
);

export const EFFECT_LABEL = Object.fromEntries(
  EVENT_EFFECT_OPTIONS.map((option) => [option.id, option.label]),
) as Record<EventEffectId, string>;

export function releaseIdbMedia(url: string): void {
  const id = idbMediaId(url);
  if (!id) return;
  void deleteMediaBlob(id).catch(() => {
    // Deleting orphaned media is best-effort only.
  });
}
