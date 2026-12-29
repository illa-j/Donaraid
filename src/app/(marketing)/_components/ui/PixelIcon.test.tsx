import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { PixelIcon } from './PixelIcon';

describe('PixelIcon', () => {
  it('renders crisp pixel rects and stays hidden from assistive tech', () => {
    const { container } = render(<PixelIcon name="rose" size={24} />);

    const svg = container.querySelector('svg');
    expect(svg).not.toBeNull();
    expect(svg).toHaveAttribute('aria-hidden', 'true');
    expect(svg).toHaveAttribute('width', '24');
    expect(svg).toHaveAttribute('height', '24');
    const paths = Array.from(svg?.querySelectorAll('path') ?? []);
    expect(paths.length).toBeGreaterThan(2);
    expect(paths.every((path) => path.getAttribute('d')?.includes('M'))).toBe(
      true,
    );
  });

  it('exposes an image role with an accessible name when titled', () => {
    render(<PixelIcon name="coin" size={16} title="Coin" />);

    const icon = screen.getByRole('img', { name: 'Coin' });
    expect(icon).toBeInTheDocument();
  });

  it('supports palette overrides for individual colours', () => {
    const { container } = render(
      <PixelIcon name="check" size={12} palette={{ m: '#000000' }} />,
    );

    const fills = Array.from(container.querySelectorAll('path')).map((path) =>
      path.getAttribute('fill'),
    );
    expect(fills).toContain('#000000');
  });
});
