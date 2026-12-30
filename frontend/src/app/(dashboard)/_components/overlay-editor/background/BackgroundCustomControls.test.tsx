import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { createDefaultBackground } from '@/app/overlay/_lib/scene-config';
import { BackgroundCustomControls } from '../BackgroundCustomControls';

describe('BackgroundCustomControls', () => {
  it('switches modes and updates solid/gradient fields', async () => {
    const updateBackground = vi.fn();
    const user = userEvent.setup();
    render(
      <BackgroundCustomControls
        background={createDefaultBackground()}
        updateBackground={updateBackground}
        uploadedImage={false}
        uploadedVideo={false}
        imageUrlInvalid={false}
        videoUrlInvalid={false}
        handleRemoveVideo={vi.fn()}
      />,
    );
    await user.click(screen.getByRole('button', { name: 'Solid color' }));
    expect(updateBackground).toHaveBeenCalledWith({ mode: 'solid' });
    await user.click(screen.getByRole('button', { name: 'Gradient' }));
    expect(updateBackground).toHaveBeenCalledWith({ mode: 'gradient' });
  });

  it('shows image URL validation and removes an image', async () => {
    const updateBackground = vi.fn();
    const user = userEvent.setup();
    render(
      <BackgroundCustomControls
        background={{
          ...createDefaultBackground(),
          mode: 'image',
          imageUrl: 'https://example.com/bg.png',
        }}
        updateBackground={updateBackground}
        uploadedImage={false}
        uploadedVideo={false}
        imageUrlInvalid
        videoUrlInvalid={false}
        handleRemoveVideo={vi.fn()}
      />,
    );
    expect(
      screen.getByText(/browsers block insecure http images/),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Remove image' }));
    expect(updateBackground).toHaveBeenCalledWith({ imageUrl: '' });
    await user.selectOptions(screen.getByLabelText('Image fit'), 'contain');
    expect(updateBackground).toHaveBeenCalledWith({ imageFit: 'contain' });
  });

  it('wires video controls and remove handler', async () => {
    const updateBackground = vi.fn();
    const handleRemoveVideo = vi.fn();
    const user = userEvent.setup();
    render(
      <BackgroundCustomControls
        background={{
          ...createDefaultBackground(),
          mode: 'video',
          videoUrl: 'idb://media_1',
          videoLoop: true,
        }}
        updateBackground={updateBackground}
        uploadedImage={false}
        uploadedVideo={false}
        imageUrlInvalid={false}
        videoUrlInvalid={false}
        handleRemoveVideo={handleRemoveVideo}
      />,
    );
    await user.click(screen.getByRole('button', { name: 'Remove video' }));
    expect(handleRemoveVideo).toHaveBeenCalledTimes(1);
    await user.click(screen.getByLabelText('Loop video'));
    expect(updateBackground).toHaveBeenCalledWith({ videoLoop: false });
    const videoUrl = screen.getByLabelText('Video URL');
    // The parent owns the controlled value in production; keep this static
    // prop mock and fire one change event instead of typing stale characters.
    // eslint-disable-next-line testing-library/prefer-user-event
    fireEvent.change(videoUrl, {
      target: { value: 'https://example.com/a.mp4' },
    });
    expect(updateBackground).toHaveBeenLastCalledWith({
      videoUrl: 'https://example.com/a.mp4',
    });
  });
});
