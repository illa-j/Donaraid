import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { SectionHeading } from './SectionHeading';

describe('SectionHeading', () => {
  it('associates the section heading with its id and renders the description', () => {
    render(
      <SectionHeading
        id="example-heading"
        index="01"
        eyebrow="Live demo"
        title="Send a gift."
        description="Tap a gift and the robot performs."
      />,
    );

    const heading = screen.getByRole('heading', {
      level: 2,
      name: 'Send a gift.',
    });

    expect(heading).toHaveAttribute('id', 'example-heading');
    expect(screen.getByText('Live demo')).toBeInTheDocument();
    expect(
      screen.getByText('Tap a gift and the robot performs.'),
    ).toBeInTheDocument();
  });

  it('omits the description when none is provided', () => {
    const { container } = render(
      <SectionHeading
        id="bare-heading"
        index="02"
        eyebrow="FAQ"
        title="Questions?"
        tone="dark"
        align="center"
      />,
    );

    expect(container.querySelectorAll('p')).toHaveLength(1);
    expect(container.firstElementChild).toHaveClass('text-center');
  });
});
