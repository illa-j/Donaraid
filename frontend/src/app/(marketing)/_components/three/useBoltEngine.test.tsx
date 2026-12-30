import { render, waitFor } from '@testing-library/react';
import { useEffect } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { useBoltEngine } from './useBoltEngine';

interface EngineSnapshot {
  readonly ready: boolean;
  readonly failed: boolean;
  readonly clips: readonly string[];
}

const { createBoltEngineMock } = vi.hoisted(() => ({
  createBoltEngineMock: vi.fn(),
}));

vi.mock('./bolt-engine', () => ({
  createBoltEngine: createBoltEngineMock,
}));

function Harness({
  modelUrl,
  onResult,
}: {
  readonly modelUrl: string;
  readonly onResult: (result: EngineSnapshot) => void;
}) {
  const { containerRef, ready, failed, clips } = useBoltEngine({
    variant: 'studio',
    eager: true,
    modelUrl,
  });
  useEffect(() => {
    onResult({ ready, failed, clips });
  }, [clips, failed, onResult, ready]);
  return <div ref={containerRef} />;
}

describe('useBoltEngine lifecycle', () => {
  beforeEach(() => {
    createBoltEngineMock.mockReset();
  });

  it('exposes clips and disposes/reloads the engine when modelUrl changes', async () => {
    const engines: {
      dispose: ReturnType<typeof vi.fn>;
      play: ReturnType<typeof vi.fn>;
      clips: readonly string[];
    }[] = [];
    createBoltEngineMock.mockImplementation(
      async (options: { onReady: () => void }) => {
        const engine = {
          clips: ['idle', `clip_${engines.length}`],
          play: vi.fn(),
          setFacing: vi.fn(),
          dispose: vi.fn(),
        };
        engines.push(engine);
        options.onReady();
        return engine;
      },
    );
    const state: { current: EngineSnapshot | null } = { current: null };
    const onResult = (result: EngineSnapshot) => {
      state.current = result;
    };
    const { rerender, unmount } = render(
      <Harness modelUrl="/models/a.glb" onResult={onResult} />,
    );
    await waitFor(() => expect(state.current?.ready).toBe(true));
    expect(state.current?.clips).toEqual(['idle', 'clip_0']);

    rerender(<Harness modelUrl="/models/b.glb" onResult={onResult} />);
    await waitFor(() => expect(createBoltEngineMock).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(state.current?.ready).toBe(true));
    expect(state.current?.clips).toEqual(['idle', 'clip_1']);
    expect(engines[0]?.dispose).toHaveBeenCalledTimes(1);
    expect(engines[1]?.dispose).not.toHaveBeenCalled();
    unmount();
    expect(engines[1]?.dispose).toHaveBeenCalledTimes(1);
  });

  it('resets failed state and retries when modelUrl changes', async () => {
    createBoltEngineMock
      .mockRejectedValueOnce(new Error('model unavailable'))
      .mockImplementationOnce(async (options: { onReady: () => void }) => {
        const engine = {
          clips: ['idle', 'wave'],
          play: vi.fn(),
          setFacing: vi.fn(),
          dispose: vi.fn(),
        };
        options.onReady();
        return engine;
      });
    const state: { current: EngineSnapshot | null } = { current: null };
    const onResult = (result: EngineSnapshot) => {
      state.current = result;
    };
    const { rerender } = render(
      <Harness modelUrl="/models/broken.glb" onResult={onResult} />,
    );
    await waitFor(() => expect(state.current?.failed).toBe(true));
    expect(state.current?.ready).toBe(false);

    rerender(<Harness modelUrl="/models/fixed.glb" onResult={onResult} />);
    await waitFor(() => expect(state.current?.failed).toBe(false));
    await waitFor(() => expect(state.current?.ready).toBe(true));
    expect(state.current?.clips).toEqual(['idle', 'wave']);
    expect(createBoltEngineMock).toHaveBeenCalledTimes(2);
  });
});
