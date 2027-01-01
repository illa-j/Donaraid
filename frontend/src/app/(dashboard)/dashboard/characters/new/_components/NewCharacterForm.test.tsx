import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { makeGeneration, makeWallet } from '@/shared/test/factories';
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
  beforeEach(() => {
    pushMock.mockClear();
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

  it('sends the original photo directly as multipart and creates a Hunyuan character generation', async () => {
    document.cookie = 'donaraid_csrf=csrf-form; path=/';
    const posted: {
      provider: FormDataEntryValue | null;
      prompt: FormDataEntryValue | null;
      imageName: string | null;
      imageSize: number | null;
      idempotencyKey: string | null;
      isFormData: boolean;
      csrf: string | null;
    }[] = [];
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      if (String(input).includes('/users/me/generations/character')) {
        const form = init?.body as FormData;
        const image = form.get('image');
        const headers = new Headers(init?.headers);
        posted.push({
          provider: form.get('provider'),
          prompt: form.get('prompt'),
          imageName:
            image && typeof image === 'object' && 'name' in image
              ? String(image.name)
              : null,
          imageSize:
            image && typeof image === 'object' && 'size' in image
              ? Number(image.size)
              : null,
          idempotencyKey: headers.get('Idempotency-Key'),
          isFormData: init?.body instanceof FormData,
          csrf: headers.get('X-CSRF-Token'),
        });
        return Promise.resolve(
          HttpResponse.json(
            makeGeneration({
              id: 'gen-new',
              type: 'character',
              provider: 'hunyuan',
              status: 'pending',
              progress: 0,
              input_image_url: null,
              completed_at: null,
            }),
            { status: 201 },
          ),
        );
      }
      return originalFetch(input, init);
    });
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 700 })),
      ),
    );
    const user = userEvent.setup();
    renderWithProviders(<NewCharacterForm />);

    const providerSelect = await screen.findByLabelText(/Provider/);
    expect(providerSelect).toHaveValue('hunyuan');
    expect(
      screen.getByRole('option', { name: /Hunyuan 2\.1 · 40 credits/ }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('option', { name: /Hy3D/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(/Local studio model — balanced quality and cost\./),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/40 credits · wallet 700 credits/),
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
    expect(posted).toHaveLength(1);
    expect(posted[0]).toMatchObject({
      provider: 'hunyuan',
      prompt: 'A moon robot',
      imageName: 'photo.png',
      imageSize: file.size,
    });
    expect(posted[0]?.idempotencyKey).toBeTruthy();
    expect(posted[0]?.isFormData).toBe(true);
    expect(posted[0]?.csrf).toBe('csrf-form');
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
    const originalFetch = globalThis.fetch;
    vi.spyOn(globalThis, 'fetch').mockImplementation((input, init) => {
      if (String(input).includes('/users/me/generations/character')) {
        return Promise.resolve(
          HttpResponse.json(
            {
              detail:
                'Not enough credits in your wallet. This job costs 40 credits.',
            },
            { status: 400 },
          ),
        );
      }
      return originalFetch(input, init);
    });
    server.use(
      http.get('*/api/v1/users/me/wallet', () =>
        HttpResponse.json(makeWallet({ balance: 700 })),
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
