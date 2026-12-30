import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { IngestTokenNotice } from './IngestTokenNotice';

describe('IngestTokenNotice', () => {
  it('copies the one-time token and warns that it will not be shown again', async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(window.navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    });
    const onDismiss = vi.fn();
    renderWithProviders(
      <IngestTokenNotice
        overlayId="ovl-1"
        token="ingest-secret"
        onDismiss={onDismiss}
      />,
    );

    expect(screen.getByText('ingest-secret')).toBeInTheDocument();
    expect(
      screen.getByText(/never shown again after you leave or refresh/i),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Copy token' }));
    expect(writeText).toHaveBeenCalledWith('ingest-secret');
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Ingest token copied.',
    );
    await user.click(screen.getByRole('button', { name: 'Dismiss' }));
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });
});
