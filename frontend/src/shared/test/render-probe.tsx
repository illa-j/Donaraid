import type { ReactElement } from 'react';

export interface RenderTracker {
  readonly renders: number;
  reset(): void;
  readonly Probe: (props: { readonly label?: string }) => ReactElement;
}

/**
 * Counts real renders of a probe component. Use it with selector hooks to
 * assert subscription isolation: a probe wrapping an unrelated slice keeps
 * the same render count while the changed slice increments.
 */
export function createRenderTracker(): RenderTracker {
  let renders = 0;

  function Probe({
    label = 'probe',
  }: {
    readonly label?: string;
  }): ReactElement {
    renders += 1;
    return <span data-render-probe={label}>{renders}</span>;
  }

  return {
    get renders() {
      return renders;
    },
    reset() {
      renders = 0;
    },
    Probe,
  };
}
