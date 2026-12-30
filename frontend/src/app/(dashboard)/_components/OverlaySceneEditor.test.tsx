import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it, vi } from 'vitest';
import { makeAnimation } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { OverlaySceneEditor } from './OverlaySceneEditor';

describe('OverlaySceneEditor', () => {
  it('loads local scene settings, previews events and applies themes', async () => {
    server.use(
      http.get('*/api/v1/users/me/animations', () =>
        HttpResponse.json([
          makeAnimation(),
          makeAnimation({
            id: 'anim-kiss',
            name: 'Blow a kiss',
            clip_name: 'kiss',
          }),
        ]),
      ),
    );
    const user = userEvent.setup();
    const onClose = vi.fn();
    renderWithProviders(
      <OverlaySceneEditor overlayId="ovl-1" onClose={onClose} />,
    );

    expect(
      await screen.findByRole('heading', {
        level: 1,
        name: 'Overlay scene editor — Bolt',
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { name: 'Bolt · overlay scene' }),
    ).toBeInTheDocument();
    const iframe = screen.getByTitle(
      'Live overlay preview',
    ) as HTMLIFrameElement;
    expect(iframe).toHaveAttribute('src', `/overlay/${'a'.repeat(64)}`);
    const postMessage = vi.spyOn(iframe.contentWindow!, 'postMessage');

    const roseButton = await screen.findByRole('button', { name: 'Rose' });
    await user.click(roseButton);
    expect(
      await screen.findByText(/Preview sent: Rose → Rose · Wave clip/),
    ).toBeInTheDocument();
    expect(postMessage).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'donaraid:preview-event' }),
      window.location.origin,
    );

    await user.selectOptions(
      screen.getByLabelText('Preview animation clip'),
      'kiss',
    );
    expect(postMessage).toHaveBeenCalledWith(
      { type: 'donaraid:preview-clip', clip: 'kiss' },
      window.location.origin,
    );

    await user.click(screen.getByRole('button', { name: /Neon night/ }));
    const stored = JSON.parse(
      window.localStorage.getItem('donaraid_overlay_settings_v1') ?? '{}',
    );
    expect(stored['ovl-1'].background.mode).toBe('preset');
    expect(stored['ovl-1'].background.presetId).toBe('neon-grid');
    expect(stored['ovl-1'].effects.ambient).toContain('sparkles');

    await user.click(screen.getByRole('button', { name: 'Close editor' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('explains a missing custom preview key and renders nothing for a missing overlay', async () => {
    const user = userEvent.setup();
    const { unmount } = renderWithProviders(
      <OverlaySceneEditor overlayId="ovl-1" onClose={vi.fn()} />,
    );
    await screen.findByRole('heading', {
      level: 1,
      name: 'Overlay scene editor — Bolt',
    });
    await user.click(screen.getByText('Custom preview event'));
    await user.click(
      screen.getByRole('button', { name: 'Send custom preview' }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Enter an event key before sending a preview event.',
    );
    unmount();

    const { container } = renderWithProviders(
      <OverlaySceneEditor overlayId="missing-overlay" onClose={vi.fn()} />,
    );
    await waitFor(() =>
      expect(
        screen.queryByRole('heading', {
          level: 1,
          name: /Overlay scene editor/,
        }),
      ).toBeNull(),
    );
    expect(container).toBeEmptyDOMElement();
  });
});
