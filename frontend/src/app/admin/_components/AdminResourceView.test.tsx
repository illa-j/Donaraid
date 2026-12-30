import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { makeCharacter, makeLiveEvent } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminResourceView } from './AdminResourceView';

describe('AdminResourceView', () => {
  it('lists, filters and links admin resources', async () => {
    server.use(
      http.get('*/api/v1/characters', () =>
        HttpResponse.json([
          makeCharacter({ id: 'char-1', name: 'Bolt' }),
          makeCharacter({ id: 'char-2', name: 'Pixel' }),
        ]),
      ),
      http.get('*/api/v1/characters/count', () => HttpResponse.json(2)),
    );
    const user = userEvent.setup();
    renderWithProviders(<AdminResourceView resource="characters" />);
    expect(await screen.findByText(/2 total/)).toBeInTheDocument();
    expect(screen.getAllByText('Bolt').length).toBeGreaterThan(0);
    await user.type(screen.getByLabelText(/Search characters/), 'pixel');
    expect(screen.queryByText('Bolt')).toBeNull();
    const hrefs = screen
      .getAllByRole('link')
      .map((link) => link.getAttribute('href'));
    expect(hrefs).toContain('/admin/content/characters/char-2');
  });

  it('marks live events as read-only', async () => {
    server.use(
      http.get('*/api/v1/live-events', () =>
        HttpResponse.json([makeLiveEvent({ id: 'evt-1', event_name: 'Rose' })]),
      ),
      http.get('*/api/v1/live-events/count', () => HttpResponse.json(1)),
    );
    renderWithProviders(<AdminResourceView resource="live-events" />);
    expect((await screen.findAllByText('Rose')).length).toBeGreaterThan(0);
    expect(screen.getByText('Read-only')).toBeInTheDocument();
    expect(screen.getByText(/This resource is read-only/)).toBeInTheDocument();
  });
});
