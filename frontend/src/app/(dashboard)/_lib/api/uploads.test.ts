import { HttpResponse, http } from 'msw';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { makeUploadPresign } from '@/shared/test/factories';
import { server } from '@/shared/test/mocks/server';
import { uploadImageFile } from './uploads';

describe('uploadImageFile', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('presigns, uploads the original file with returned headers and returns public_url', async () => {
    const presignBodies: Record<string, unknown>[] = [];
    const putRequests: {
      url: string;
      method: string | undefined;
      headers: HeadersInit | undefined;
      body: BodyInit | null | undefined;
      credentials: RequestCredentials | undefined;
    }[] = [];
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      const url = String(input);
      if (url === 'https://uploads.example/put/photo') {
        putRequests.push({
          url,
          method: init?.method,
          headers: init?.headers,
          body: init?.body,
          credentials: init?.credentials,
        });
        return Promise.resolve({ ok: true, status: 200 } as Response);
      }
      return originalFetch(input, init);
    });
    server.use(
      http.post('*/api/v1/uploads/presign', async ({ request }) => {
        presignBodies.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json(
          makeUploadPresign({
            upload_url: 'https://uploads.example/put/photo',
            headers: { 'Content-Type': 'image/png' },
            public_url: 'https://cdn.donaraid.example/photo.png',
          }),
          { status: 201 },
        );
      }),
    );
    const file = new File(['image-bytes'], 'photo.png', {
      type: 'image/png',
    });

    await expect(uploadImageFile(file)).resolves.toBe(
      'https://cdn.donaraid.example/photo.png',
    );
    expect(presignBodies).toEqual([
      { content_type: 'image/png', size_bytes: file.size },
    ]);
    expect(putRequests).toEqual([
      {
        url: 'https://uploads.example/put/photo',
        method: 'PUT',
        headers: { 'Content-Type': 'image/png' },
        body: file,
        credentials: 'omit',
      },
    ]);
  });

  it('rejects unsupported, empty and oversized files before presigning', async () => {
    const presign = vi.fn();
    server.use(
      http.post('*/api/v1/uploads/presign', () => {
        presign();
        return HttpResponse.json(makeUploadPresign(), { status: 201 });
      }),
    );
    await expect(
      uploadImageFile(new File(['text'], 'notes.txt', { type: 'text/plain' })),
    ).rejects.toThrow('Use a PNG, JPG or WebP image.');
    await expect(
      uploadImageFile(new File([], 'empty.png', { type: 'image/png' })),
    ).rejects.toThrow('non-empty');
    const large = new File(['x'], 'large.png', { type: 'image/png' });
    Object.defineProperty(large, 'size', { value: 10 * 1024 * 1024 + 1 });
    await expect(uploadImageFile(large)).rejects.toThrow('larger than 10 MB');
    expect(presign).not.toHaveBeenCalled();
  });

  it('surfaces presign and upload failures', async () => {
    const originalFetch = globalThis.fetch;
    server.use(
      http.post('*/api/v1/uploads/presign', () =>
        HttpResponse.json({ detail: 'Storage unavailable' }, { status: 503 }),
      ),
    );
    await expect(
      uploadImageFile(new File(['x'], 'photo.webp', { type: 'image/webp' })),
    ).rejects.toMatchObject({
      name: 'ApiError',
      status: 503,
      message: 'Storage unavailable',
    });

    server.use(
      http.post('*/api/v1/uploads/presign', () =>
        HttpResponse.json(makeUploadPresign(), { status: 201 }),
      ),
    );
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      if (String(input) === 'https://uploads.example/upload') {
        return Promise.resolve({ ok: false, status: 500 } as Response);
      }
      return originalFetch(input, init);
    });
    await expect(
      uploadImageFile(new File(['x'], 'photo.webp', { type: 'image/webp' })),
    ).rejects.toThrow('Image upload failed (500).');
  });
});
