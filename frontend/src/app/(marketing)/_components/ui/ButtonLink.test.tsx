import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ButtonLink } from './ButtonLink';

describe('ButtonLink', () => {
  it('renders hash anchors as native links with arcade button classes', () => {
    render(<ButtonLink href="#demo">Try demo</ButtonLink>);

    const link = screen.getByRole('link', { name: 'Try demo' });
    expect(link).toHaveAttribute('href', '#demo');
    expect(link).toHaveClass('btn', 'btn-primary');
  });

  it('supports the secondary variant and small size', () => {
    render(
      <ButtonLink href="#pricing" variant="secondary" size="sm">
        Pricing
      </ButtonLink>,
    );

    const link = screen.getByRole('link', { name: 'Pricing' });
    expect(link).toHaveClass('btn', 'btn-secondary', 'btn-sm');
  });

  it('uses client navigation for internal routes', () => {
    render(<ButtonLink href="/">Back home</ButtonLink>);

    expect(screen.getByRole('link', { name: 'Back home' })).toHaveAttribute(
      'href',
      '/',
    );
  });
});
