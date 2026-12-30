import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  makeGeneration,
  makeUploadPresign,
  makeWallet,
} from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { NewCharacterForm } from './NewCharacterForm';

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: pushMock }),
}));

class LoadedImage {
  naturalWidth = 1280;
  naturalHeight = 640;
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  set src(_value: string) {
    queueMicrotask(() => this.onload?.());
  }
}

describe('NewCharacterForm', () => {
  let originalFetch: typeof globalThis.fetch;

  beforeEach(() => {
    pushMock.mockClear();
    originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      if (String(input).startsWith('https://uploads.example/')) {
        return Promise.resolve({ ok: true, status: 200 } as Response);
      }
      return originalFetch(input, init);
    });
    Object.defineProperty(URL, 'createObjectURL', {
      value: vi.fn(() => 'blob:mock-image'),
      configurable: true,
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      value: vi.fn(),
      configurable: true,
    });
    Object.defineProperty(window, 'Image', {
      value: LoadedImage,
      configurable: true,
    });
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      fillStyle: '',
      fillRect: vi.fn(),
      drawImage: vi.fn(),
    } as unknown as CanvasRenderingContext2D);
    vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
      'data:image/jpeg;base64,resized',
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('uploads the original photo, creates a character generation with the chosen provider and navigates to generations', async () => {
    const presignBodies: Record<string, unknown>[] = [];
    const posted: Record<string, unknown>[] = [];
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 700 })),
      ),
      http.post('*/api/v1/uploads/presign', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        presignBodies.push(body);
        return HttpResponse.json(
          makeUploadPresign({
            public_url:
              'https://cdn.donaraid.example/users/user-1/uploads/ref.png',
            headers: { 'Content-Type': 'image/png' },
          }),
          { status: 201 },
        );
      }),
      http.post('*/api/v1/users/me/generations', async ({ request }) => {
        const body = (await request.json()) as Record<string, unknown>;
        posted.push(body);
        return HttpResponse.json(
          makeGeneration({
            id: 'gen-new',
            type: 'character',
            provider: 'hy3d36',
            status: 'pending',
            progress: 0,
            completed_at: null,
          }),
          { status: 201 },
        );
      }),
    );
    const user = userEvent.setup();
    renderWithProviders(<NewCharacterForm />);

    const providerSelect = await screen.findByLabelText(/Provider/);
    expect(
      screen.getByRole('option', { name: /Hunyuan 2\.1 · 40 credits/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('option', { name: /Hy3D 3\.6 · 600 credits/ }),
    ).toBeInTheDocument();
    await user.selectOptions(providerSelect, 'hy3d36');
    expect(
      screen.getByText(/Tencent API — higher detail for complex references/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/600 credits · wallet 700 credits/),
    ).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Generate character' }),
    );
    expect(await screen.findByRole('alert')).toBeInTheDocument();

    const file = new File(['image-bytes'], 'photo.png', { type: 'image/png' });
    await user.upload(screen.getByLabelText('Upload photo'), file);
    await screen.findByAltText('Uploaded reference preview');
    await user.type(screen.getByLabelText(/Character prompt/), 'A moon robot');
    await user.click(
      screen.getByRole('button', { name: 'Generate character' }),
    );

    await waitFor(() =>
      expect(pushMock).toHaveBeenCalledWith('/dashboard/generations'),
    );
    expect(presignBodies).toEqual([
      { content_type: 'image/png', size_bytes: file.size },
    ]);
    expect(posted[0]).toEqual({
      type: 'character',
      provider: 'hy3d36',
      prompt: 'A moon robot',
      input_image_url:
        'https://cdn.donaraid.example/users/user-1/uploads/ref.png',
    });
  });

  it('blocks submission when the wallet cannot afford the selected provider', async () => {
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 10 })),
      ),
    );
    renderWithProviders(<NewCharacterForm />);
    await screen.findByLabelText(/Provider/);
    expect(
      screen.getByText(/Not enough credits for Hunyuan 2\.1/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Generate character' }),
    ).toBeDisabled();
  });

  it('shows API errors from generation creation', async () => {
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 700 })),
      ),
      http.post('*/api/v1/users/me/generations', () =>
        HttpResponse.json(
          {
            detail:
              'Not enough credits in your wallet. This job costs 40 credits.',
          },
          { status: 400 },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<NewCharacterForm />);
    await screen.findByLabelText(/Provider/);
    await user.upload(
      screen.getByLabelText('Upload photo'),
      new File(['image-bytes'], 'photo.png', { type: 'image/png' }),
    );
    await screen.findByAltText('Uploaded reference preview');
    await user.type(screen.getByLabelText(/Character prompt/), 'Moon robot');
    await user.click(
      screen.getByRole('button', { name: 'Generate character' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Not enough credits in your wallet',
    );
    expect(
      screen.getByRole('link', { name: 'Top up credits' }),
    ).toBeInTheDocument();
    expect(pushMock).not.toHaveBeenCalled();
  });
});
