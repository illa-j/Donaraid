import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { FaqItem } from './FaqItem';

describe('FaqItem', () => {
  const entry = {
    question: 'What exactly is Donaraid?',
    answer: 'A cloud platform for AI-powered live streams.',
  };

  it('renders a closed details row by default', () => {
    const { container } = render(<FaqItem entry={entry} />);

    const details = container.querySelector('details');
    expect(details).not.toBeNull();
    expect(details?.open).toBe(false);
    expect(details).toHaveAttribute('name', 'faq');
    expect(screen.getByText(entry.question)).toBeInTheDocument();
    expect(screen.getByText(entry.answer)).toBeInTheDocument();
  });

  it('can start open for the first FAQ entry', () => {
    const { container } = render(<FaqItem entry={entry} defaultOpen />);

    expect(container.querySelector('details')?.open).toBe(true);
  });
});
