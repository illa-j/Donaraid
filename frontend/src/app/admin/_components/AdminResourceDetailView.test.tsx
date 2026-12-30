import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { makeLiveEvent } from '@/shared/test/factories';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { AdminResourceDetailView } from './AdminResourceDetailView';

describe('AdminResourceDetailView', () => {
  it('renders live events as read-only with no delete action', async () => {
    server.use(
      http.get('*/api/v1/live-events/:id', () =>
        HttpResponse.json(makeLiveEvent({ id: 'evt-1' })),
      ),
    );
    renderWithProviders(
      <AdminResourceDetailView resource="live-events" recordId="evt-1" />,
    );
    expect(await screen.findByText('Read-only resource')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Delete/ })).toBeNull();
    expect(screen.getByText('overlay_id')).toBeInTheDocument();
  });
});
