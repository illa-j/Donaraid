import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { CreditCostsCard } from './CreditCostsCard';

describe('CreditCostsCard', () => {
  it('shows Hunyuan and animation costs from the API', async () => {
    renderWithProviders(<CreditCostsCard />);
    expect(await screen.findByText('Hunyuan 2.1')).toBeInTheDocument();
    expect(screen.queryByText('Hy3D 3.6')).not.toBeInTheDocument();
    expect(
      screen.getByText('Local studio model — balanced quality and cost.'),
    ).toBeInTheDocument();
    expect(screen.getByText('40 credits')).toBeInTheDocument();
    expect(screen.queryByText('600 credits')).not.toBeInTheDocument();
    expect(screen.getByText('25 credits')).toBeInTheDocument();
    expect(
      screen.getByText(/Credits are charged when a generation starts\./),
    ).toBeInTheDocument();
    expect(screen.queryByText(/refunded|refund/i)).not.toBeInTheDocument();
  });

  it('shows an error when generation options fail to load', async () => {
    server.use(
      http.get('*/api/v1/generations/options', () =>
        HttpResponse.json({ detail: 'boom' }, { status: 500 }),
      ),
    );
    renderWithProviders(<CreditCostsCard />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not load generation prices.',
    );
  });
});
