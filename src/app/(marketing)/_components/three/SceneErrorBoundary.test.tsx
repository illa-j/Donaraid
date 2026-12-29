import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { SceneErrorBoundary } from './SceneErrorBoundary';

function CrashingScene(): never {
  throw new Error('WebGL context lost');
}

describe('SceneErrorBoundary', () => {
  it('renders the fallback when a 3D scene throws', () => {
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <SceneErrorBoundary fallback={<p>Static fallback</p>}>
        <CrashingScene />
      </SceneErrorBoundary>,
    );

    expect(screen.getByText('Static fallback')).toBeInTheDocument();
    consoleSpy.mockRestore();
  });

  it('renders children untouched when nothing fails', () => {
    render(
      <SceneErrorBoundary fallback={<p>Static fallback</p>}>
        <p>Live scene</p>
      </SceneErrorBoundary>,
    );

    expect(screen.getByText('Live scene')).toBeInTheDocument();
    expect(screen.queryByText('Static fallback')).toBeNull();
  });
});
