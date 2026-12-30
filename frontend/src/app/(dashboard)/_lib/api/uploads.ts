import { apiPost } from '@/shared/api/client';
import {
  uploadContentTypeSchema,
  uploadPresignRequestSchema,
  uploadPresignResponseDtoSchema,
} from './schemas';

const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

export async function uploadImageFile(file: File): Promise<string> {
  if (!uploadContentTypeSchema.safeParse(file.type).success) {
    throw new Error('Use a PNG, JPG or WebP image.');
  }
  if (file.size <= 0) {
    throw new Error('Choose a non-empty image file.');
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    throw new Error('That image is larger than 10 MB. Pick a smaller file.');
  }
  const request = uploadPresignRequestSchema.parse({
    content_type: file.type,
    size_bytes: file.size,
  });
  const presigned = uploadPresignResponseDtoSchema.parse(
    await apiPost('/uploads/presign', request),
  );
  let response: Response;
  try {
    response = await fetch(presigned.upload_url, {
      method: presigned.method || 'PUT',
      headers: presigned.headers,
      body: file,
      credentials: 'omit',
      cache: 'no-store',
    });
  } catch {
    throw new Error(
      'Could not upload the image. Check your connection and try again.',
    );
  }
  if (!response.ok) {
    throw new Error(`Image upload failed (${response.status}).`);
  }
  return presigned.public_url;
}
