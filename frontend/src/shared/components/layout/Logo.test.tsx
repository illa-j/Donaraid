import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { Logo } from './Logo';

describe('Logo', () => {
  it('renders the Donaraid wordmark and a decorative brand icon', () => {
    const { container } = render(<Logo />);

    expect(screen.getByText('DONARAID')).toBeInTheDocument();

    const mark = container.querySelector('img');
    expect(mark).not.toBeNull();
    expect(mark?.getAttribute('src')).toContain('icon-64.png');
    expect(mark).toHaveAttribute('alt', '');
    expect(mark).toHaveAttribute('aria-hidden', 'true');
  });

  it('marks the header mark as a high-priority LCP candidate', () => {
    const { container } = render(<Logo priority />);

    const mark = container.querySelector('img');
    expect(mark).toHaveAttribute('fetchpriority', 'high');
  });

  it('switches the wordmark colour for dark surfaces', () => {
    render(<Logo tone="light" />);

    expect(screen.getByText('DONARAID')).toHaveClass('text-white');
  });
});
