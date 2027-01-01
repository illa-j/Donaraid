import { describe, expect, it } from 'vitest';
import { createIdempotencyKey, validateGenerationImage } from './uploads';

describe('validateGenerationImage', () => {
  it('accepts supported non-empty images up to 10 MB', () => {
    expect(() =>
      validateGenerationImage(
        new File(['image-bytes'], 'photo.png', { type: 'image/png' }),
      ),
    ).not.toThrow();
    expect(() =>
      validateGenerationImage(
        new File(['image-bytes'], 'photo.webp', { type: 'image/webp' }),
      ),
    ).not.toThrow();
  });

  it('rejects unsupported, empty and oversized files', () => {
    expect(() =>
      validateGenerationImage(
        new File(['text'], 'notes.txt', { type: 'text/plain' }),
      ),
    ).toThrow('Use a PNG, JPG or WebP image.');
    expect(() =>
      validateGenerationImage(new File([], 'empty.png', { type: 'image/png' })),
    ).toThrow('non-empty');
    const large = new File(['x'], 'large.png', { type: 'image/png' });
    Object.defineProperty(large, 'size', { value: 10 * 1024 * 1024 + 1 });
    expect(() => validateGenerationImage(large)).toThrow('larger than 10 MB');
  });
});

describe('createIdempotencyKey', () => {
  it('returns a stable non-empty key per call', () => {
    const first = createIdempotencyKey();
    const second = createIdempotencyKey();
    expect(first).toBeTruthy();
    expect(second).toBeTruthy();
    expect(first).not.toBe(second);
  });
});
