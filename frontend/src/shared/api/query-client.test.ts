import { describe, expect, it } from 'vitest';
import { ApiError } from './client';
import { makeQueryClient } from './query-client';

describe('makeQueryClient', () => {
  it('has production defaults and retries only server errors once', () => {
    const client = makeQueryClient();
    const queryDefaults = client.getDefaultOptions().queries;
    expect(queryDefaults?.staleTime).toBe(30_000);
    expect(queryDefaults?.refetchOnWindowFocus).toBe(false);

    const retry = queryDefaults?.retry as (
      failureCount: number,
      error: unknown,
    ) => boolean;
    expect(retry(0, new ApiError(404, 'Not found', null))).toBe(false);
    expect(retry(0, new ApiError(500, 'Server error', null))).toBe(true);
    expect(retry(1, new ApiError(500, 'Server error', null))).toBe(false);
    expect(retry(0, new Error('Network'))).toBe(true);
    expect(retry(1, new Error('Network'))).toBe(false);
    expect(client.getDefaultOptions().mutations?.retry).toBe(false);
  });
});
