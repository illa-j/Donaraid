import { QueryClientProvider } from '@tanstack/react-query';
import {
  render,
  renderHook,
  type RenderHookOptions,
  type RenderOptions,
} from '@testing-library/react';
import type { ReactElement, ReactNode } from 'react';
import { createTestQueryClient } from './query-client';

type ProviderOptions = {
  readonly queryClient?: ReturnType<typeof createTestQueryClient>;
};

function makeWrapper(queryClient: ReturnType<typeof createTestQueryClient>) {
  return function TestProviders({
    children,
  }: {
    readonly children: ReactNode;
  }) {
    return (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
  };
}

export function renderWithProviders(
  ui: ReactElement,
  options: RenderOptions &
    ProviderOptions & {
      readonly wrapper?: React.ComponentType<{ children: ReactNode }>;
    } = {},
) {
  const queryClient = options.queryClient ?? createTestQueryClient();
  const Wrapper = makeWrapper(queryClient);
  const InnerWrapper = options.wrapper;
  const wrapper = InnerWrapper
    ? ({ children }: { readonly children: ReactNode }) => (
        <Wrapper>
          <InnerWrapper>{children}</InnerWrapper>
        </Wrapper>
      )
    : Wrapper;
  return {
    queryClient,
    ...render(ui, { ...options, wrapper }),
  };
}

export function renderHookWithProviders<Result, Props>(
  hook: (initialProps: Props) => Result,
  options: RenderHookOptions<Props> & ProviderOptions = {},
) {
  const queryClient = options.queryClient ?? createTestQueryClient();
  return {
    queryClient,
    ...renderHook(hook, { ...options, wrapper: makeWrapper(queryClient) }),
  };
}
