import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { CSRF_COOKIE_NAME } from '@/shared/api/client';
import { ADMIN_SESSION_EXPIRED_EVENT, adminApiClient } from './client';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('admin API client', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-admin; path=/`;
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = `${CSRF_COOKIE_NAME}=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT`;
  });

  it('refreshes via /admins/refresh and retries with CSRF headers', async () => {
    fetchMock.mockImplementation(async (url: string) => {
      if (url.endsWith('/admins/refresh')) {
        return new Response(null, { status: 204 });
      }
      const calls = fetchMock.mock.calls.filter(([callUrl]) => callUrl === url);
      return calls.length === 1
        ? jsonResponse({ detail: 'Expired' }, 401)
        : jsonResponse({ id: 'admin-1', username: 'root', is_owner: true });
    });

    const result = await adminApiClient.get<{ id: string }>('/admins/me');
    expect(result.id).toBe('admin-1');
    const refreshCall = fetchMock.mock.calls.find(([url]) =>
      String(url).endsWith('/admins/refresh'),
    );
    expect(refreshCall?.[1]).toMatchObject({
      method: 'POST',
      credentials: 'include',
    });
    expect(
      (refreshCall?.[1] as RequestInit).headers as Record<string, string>,
    ).toMatchObject({ 'X-CSRF-Token': 'csrf-admin' });
    expect(
      fetchMock.mock.calls.some(([url]) => String(url).includes('/users/auth')),
    ).toBe(false);
  });

  it('emits the admin session-expired event when refresh fails', async () => {
    const expired = vi.fn();
    window.addEventListener(ADMIN_SESSION_EXPIRED_EVENT, expired);
    fetchMock.mockImplementation(async (url: string) => {
      if (url.endsWith('/admins/refresh')) {
        return new Response(null, { status: 401 });
      }
      return jsonResponse({ detail: 'Unauthorized' }, 401);
    });

    await expect(adminApiClient.get('/admins/me')).rejects.toMatchObject({
      status: 401,
    });
    expect(expired).toHaveBeenCalledTimes(1);
    window.removeEventListener(ADMIN_SESSION_EXPIRED_EVENT, expired);
  });

  it('does not try to refresh a failed admin login', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({ detail: 'Invalid credentials' }, 401),
    );
    await expect(
      adminApiClient.post(
        '/admins/login',
        { username: 'root', password: 'wrong' },
        { skipRefresh: true },
      ),
    ).rejects.toMatchObject({ status: 401, message: 'Invalid credentials' });
    expect(
      fetchMock.mock.calls.some(([url]) =>
        String(url).includes('/admins/refresh'),
      ),
    ).toBe(false);
  });
});
