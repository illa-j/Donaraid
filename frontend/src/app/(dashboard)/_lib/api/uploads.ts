const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp']);

export function validateGenerationImage(file: File): void {
  if (!ACCEPTED_TYPES.has(file.type)) {
    throw new Error('Use a PNG, JPG or WebP image.');
  }
  if (file.size <= 0) {
    throw new Error('Choose a non-empty image file.');
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    throw new Error('That image is larger than 10 MB. Pick a smaller file.');
  }
}

export function createIdempotencyKey(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}
