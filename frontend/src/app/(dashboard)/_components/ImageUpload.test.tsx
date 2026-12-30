import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ImageUpload } from './ImageUpload';

const createObjectURL = vi.fn(() => 'blob:mock-image');
const revokeObjectURL = vi.fn();
let drawImage = vi.fn();

class LoadedImage {
  naturalWidth = 1280;
  naturalHeight = 640;
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  set src(_value: string) {
    queueMicrotask(() => this.onload?.());
  }
}

class BrokenImage {
  naturalWidth = 0;
  naturalHeight = 0;
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  set src(_value: string) {
    queueMicrotask(() => this.onerror?.());
  }
}

function Harness({
  onFileChange,
}: {
  readonly onFileChange?: (file: File | null) => void;
}) {
  const [value, setValue] = useState<string | null>(null);
  return (
    <ImageUpload
      value={value}
      onChange={setValue}
      onFileChange={onFileChange}
    />
  );
}

describe('ImageUpload', () => {
  beforeEach(() => {
    createObjectURL.mockClear();
    revokeObjectURL.mockClear();
    Object.defineProperty(URL, 'createObjectURL', {
      value: createObjectURL,
      configurable: true,
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      value: revokeObjectURL,
      configurable: true,
    });
    Object.defineProperty(window, 'Image', {
      value: LoadedImage,
      configurable: true,
    });
    drawImage = vi.fn();
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      fillStyle: '',
      fillRect: vi.fn(),
      drawImage,
    } as unknown as CanvasRenderingContext2D);
    vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
      'data:image/jpeg;base64,resized',
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('rejects unsupported file types and oversized files', async () => {
    // The native file picker filters by accept, but drag/drop and other
    // browsers can still deliver an unsupported type to the change handler.
    const user = userEvent.setup({ applyAccept: false });
    const onChange = vi.fn();
    const onFileChange = vi.fn();
    render(
      <ImageUpload
        value={null}
        onChange={onChange}
        onFileChange={onFileChange}
      />,
    );
    const input = screen.getByLabelText('Upload photo');

    await user.upload(
      input,
      new File(['text'], 'notes.txt', { type: 'text/plain' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Use a PNG, JPG or WebP image.',
    );
    expect(onChange).not.toHaveBeenCalled();

    const large = new File(['x'], 'large.png', { type: 'image/png' });
    Object.defineProperty(large, 'size', { value: 10 * 1024 * 1024 + 1 });
    await user.upload(input, large);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'That image is larger than 10 MB. Pick a smaller file.',
    );
    expect(onChange).not.toHaveBeenCalled();
    expect(onFileChange).not.toHaveBeenCalled();
    expect(createObjectURL).not.toHaveBeenCalled();
  });

  it('resizes a valid image, passes the original file, shows preview and removes it', async () => {
    const user = userEvent.setup();
    const onFileChange = vi.fn();
    render(<Harness onFileChange={onFileChange} />);
    const input = screen.getByLabelText('Upload photo');
    const file = new File(['image-bytes'], 'photo.png', { type: 'image/png' });

    await user.upload(input, file);

    expect(
      await screen.findByAltText('Uploaded reference preview'),
    ).toHaveAttribute('src', 'data:image/jpeg;base64,resized');
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:mock-image');
    expect(HTMLCanvasElement.prototype.toDataURL).toHaveBeenCalledWith(
      'image/jpeg',
      0.82,
    );
    expect(drawImage).toHaveBeenCalled();
    expect(onFileChange).toHaveBeenCalledWith(file);
    expect(screen.getByLabelText('Replace photo')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Remove' }));
    expect(onFileChange).toHaveBeenLastCalledWith(null);
    expect(screen.queryByAltText('Uploaded reference preview')).toBeNull();
    expect(screen.getByLabelText('Upload photo')).toHaveFocus();
  });

  it('reports image decode failures and canvas failures', async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    Object.defineProperty(window, 'Image', {
      value: BrokenImage,
      configurable: true,
    });
    const { rerender } = render(
      <ImageUpload value={null} onChange={onChange} />,
    );
    await user.upload(
      screen.getByLabelText('Upload photo'),
      new File(['broken'], 'broken.png', { type: 'image/png' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not read that image.',
    );
    expect(onChange).not.toHaveBeenCalled();
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:mock-image');

    Object.defineProperty(window, 'Image', {
      value: LoadedImage,
      configurable: true,
    });
    vi.mocked(HTMLCanvasElement.prototype.getContext).mockReturnValueOnce(null);
    rerender(
      <ImageUpload value="data:image/png;base64,old" onChange={onChange} />,
    );
    await user.upload(
      screen.getByLabelText('Replace photo'),
      new File(['image'], 'photo.webp', { type: 'image/webp' }),
    );
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent(
        'Canvas is not available in this browser.',
      ),
    );
    expect(onChange).not.toHaveBeenCalled();
  });
});
