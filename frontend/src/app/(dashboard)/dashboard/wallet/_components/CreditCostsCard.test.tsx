import { screen } from '@testing-library/react';
import { HttpResponse, http } from 'msw';
import { describe, expect, it } from 'vitest';
import { renderWithProviders } from '@/shared/test/render';
import { server } from '@/shared/test/mocks/server';
import { CreditCostsCard } from './CreditCostsCard';

describe('CreditCostsCard', () => {
  it('shows provider options and animation cost from the API', async () => {
    renderWithProviders(<CreditCostsCard />);
    expect(await screen.findByText('Hunyuan 2.1')).toBeInTheDocument();
    expect(screen.getByText('Hy3D 3.6')).toBeInTheDocument();
    expect(
      screen.getByText('Tencent API — higher detail for complex references.'),
    ).toBeInTheDocument();
    expect(screen.getByText('40 credits')).toBeInTheDocument();
    expect(screen.getByText('600 credits')).toBeInTheDocument();
    expect(screen.getByText('25 credits')).toBeInTheDocument();
    expect(screen.getByText(/automatically refunded/)).toBeInTheDocument();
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
