export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? '/api/v1'
).replace(/\/+$/, '');

export const CSRF_COOKIE_NAME = 'donaraid_csrf';
export const SESSION_EXPIRED_EVENT = 'donaraid:session-expired';

export type QueryValue =
  | string
  | number
  | boolean
  | null
  | undefined
  | readonly (string | number | boolean)[];

export interface ApiRequestOptions {
  readonly method?: string;
  readonly body?: unknown;
  readonly query?: Record<string, QueryValue>;
  readonly signal?: AbortSignal;
  readonly headers?: Record<string, string>;
  readonly skipRefresh?: boolean;
}

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;
  readonly fieldErrors: Readonly<Record<string, string>>;

  constructor(
    status: number,
    message: string,
    detail: unknown,
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    this.fieldErrors = fieldErrors;
  }
}

export function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
  const prefix = `${name}=`;
  for (const part of document.cookie.split(';')) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      const value = trimmed.slice(prefix.length);
      try {
        return decodeURIComponent(value);
      } catch {
        return value;
      }
    }
  }
  return null;
}

export function toApiErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return 'Something went wrong. Please try again.';
}

function buildQueryString(
  query: Record<string, QueryValue> | undefined,
): string {
  if (!query) return '';
  const params = new URLSearchParams();
  for (const [key, raw] of Object.entries(query)) {
    if (raw === null || raw === undefined || raw === '') continue;
    if (Array.isArray(raw)) {
      for (const value of raw) {
        if (value === null || value === undefined || value === '') continue;
        params.append(key, String(value));
      }
    } else {
      params.append(key, String(raw));
    }
  }
  const serialized = params.toString();
  return serialized ? `?${serialized}` : '';
}

export function buildApiUrl(
  path: string,
  query?: Record<string, QueryValue>,
): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE_URL}${normalizedPath}${buildQueryString(query)}`;
}

function parseErrorResponse(status: number, data: unknown): ApiError {
  const detail =
    data && typeof data === 'object' && 'detail' in data
      ? (data as { detail: unknown }).detail
      : data;
  const fieldErrors: Record<string, string> = {};
  let message = 'Request failed.';

  if (typeof detail === 'string' && detail.trim()) {
    message = detail;
  } else if (Array.isArray(detail)) {
    const messages: string[] = [];
    for (const item of detail) {
      if (!item || typeof item !== 'object') continue;
      const record = item as { loc?: unknown; msg?: unknown };
      const msg =
        typeof record.msg === 'string' ? record.msg : 'Invalid value.';
      if (Array.isArray(record.loc)) {
        const field = [...record.loc]
          .reverse()
          .find((segment) => typeof segment === 'string' && segment !== 'body');
        if (typeof field === 'string') {
          fieldErrors[field] = msg;
        }
      }
      messages.push(msg);
    }
    if (messages.length > 0) {
      message = messages[0]!;
    }
  } else if (status === 401) {
    message = 'Your session has expired. Please sign in again.';
  } else if (status === 403) {
    message = 'You do not have permission to do that.';
  } else if (status === 404) {
    message = 'Not found.';
  } else if (status >= 500) {
    message = 'The API server is unavailable. Please try again.';
  }

  return new ApiError(status, message, detail ?? data, fieldErrors);
}

function emitSessionExpired(eventName: string): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new Event(eventName));
}

function serializeBody(body: unknown): {
  payload: BodyInit | undefined;
  contentType: string | null;
} {
  if (body === undefined || body === null) {
    return { payload: undefined, contentType: null };
  }
  if (
    typeof body === 'string' ||
    body instanceof Blob ||
    body instanceof FormData ||
    body instanceof URLSearchParams ||
    body instanceof ArrayBuffer
  ) {
    return { payload: body as BodyInit, contentType: null };
  }
  return {
    payload: JSON.stringify(body),
    contentType: 'application/json',
  };
}

async function sendRequest(
  url: string,
  method: string,
  options: ApiRequestOptions,
): Promise<Response> {
  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  const { payload, contentType } = serializeBody(options.body);
  if (contentType && !headers.has('Content-Type')) {
    headers.set('Content-Type', contentType);
  }
  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS') {
    const csrf = readCookie(CSRF_COOKIE_NAME);
    if (csrf && !headers.has('X-CSRF-Token')) {
      headers.set('X-CSRF-Token', csrf);
    }
  }
  return fetch(url, {
    method,
    headers,
    body: method === 'GET' || method === 'HEAD' ? undefined : payload,
    credentials: 'include',
    cache: 'no-store',
    signal: options.signal,
  });
}

export interface ApiClientConfig {
  readonly refreshPath: string;
  readonly sessionExpiredEvent: string;
  readonly skipRefreshPrefixes?: readonly string[];
}

export interface ApiClient {
  readonly request: <T>(
    path: string,
    options?: ApiRequestOptions,
  ) => Promise<T>;
  readonly get: <T>(
    path: string,
    options?: Omit<ApiRequestOptions, 'method' | 'body'>,
  ) => Promise<T>;
  readonly post: <T>(
    path: string,
    body?: unknown,
    options?: Omit<ApiRequestOptions, 'method' | 'body'>,
  ) => Promise<T>;
  readonly postForm: <T>(
    path: string,
    form: FormData,
    options?: Omit<ApiRequestOptions, 'method' | 'body'>,
  ) => Promise<T>;
  readonly patch: <T>(
    path: string,
    body?: unknown,
    options?: Omit<ApiRequestOptions, 'method' | 'body'>,
  ) => Promise<T>;
  readonly delete: <T>(
    path: string,
    options?: Omit<ApiRequestOptions, 'method' | 'body'>,
  ) => Promise<T>;
  readonly refresh: () => Promise<boolean>;
}

export function createApiClient(config: ApiClientConfig): ApiClient {
  let refreshPromise: Promise<boolean> | null = null;
  const skipPrefixes = config.skipRefreshPrefixes ?? [];

  const performRefresh = async (): Promise<boolean> => {
    const headers: Record<string, string> = {};
    const csrf = readCookie(CSRF_COOKIE_NAME);
    if (csrf) headers['X-CSRF-Token'] = csrf;
    try {
      const response = await fetch(buildApiUrl(config.refreshPath), {
        method: 'POST',
        credentials: 'include',
        headers,
        cache: 'no-store',
      });
      return response.status === 204;
    } catch {
      return false;
    }
  };

  const refresh = (): Promise<boolean> => {
    if (!refreshPromise) {
      refreshPromise = performRefresh().finally(() => {
        refreshPromise = null;
      });
    }
    return refreshPromise;
  };

  const request = async <T>(
    path: string,
    options: ApiRequestOptions = {},
  ): Promise<T> => {
    const method = (options.method ?? 'GET').toUpperCase();
    const url = buildApiUrl(path, options.query);
    let response = await sendRequest(url, method, options);
    const skipRefreshPath = skipPrefixes.some((prefix) =>
      path.startsWith(prefix),
    );

    if (
      response.status === 401 &&
      !options.skipRefresh &&
      !skipRefreshPath &&
      !path.startsWith('/users/auth/')
    ) {
      const refreshed = await refresh();
      if (refreshed) {
        response = await sendRequest(url, method, options);
      } else {
        emitSessionExpired(config.sessionExpiredEvent);
      }
    }

    if (response.status === 204) {
      return undefined as T;
    }

    const text = await response.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = text;
      }
    }

    if (!response.ok) {
      throw parseErrorResponse(response.status, data);
    }

    return data as T;
  };

  return {
    request,
    get: <T>(
      path: string,
      options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
    ) => request<T>(path, { ...options, method: 'GET' }),
    post: <T>(
      path: string,
      body?: unknown,
      options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
    ) => request<T>(path, { ...options, method: 'POST', body }),
    postForm: <T>(
      path: string,
      form: FormData,
      options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
    ) => request<T>(path, { ...options, method: 'POST', body: form }),
    patch: <T>(
      path: string,
      body?: unknown,
      options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
    ) => request<T>(path, { ...options, method: 'PATCH', body }),
    delete: <T>(
      path: string,
      options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
    ) => request<T>(path, { ...options, method: 'DELETE' }),
    refresh,
  };
}

const userApiClient = createApiClient({
  refreshPath: '/users/auth/refresh',
  sessionExpiredEvent: SESSION_EXPIRED_EVENT,
  skipRefreshPrefixes: ['/users/auth/'],
});

export function refreshSession(): Promise<boolean> {
  return userApiClient.refresh();
}

export function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  return userApiClient.request<T>(path, options);
}

export function apiGet<T>(
  path: string,
  options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
): Promise<T> {
  return userApiClient.get<T>(path, options);
}

export function apiPost<T>(
  path: string,
  body?: unknown,
  options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
): Promise<T> {
  return userApiClient.post<T>(path, body, options);
}

export function apiPostForm<T>(
  path: string,
  form: FormData,
  options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
): Promise<T> {
  return userApiClient.postForm<T>(path, form, options);
}

export function apiPatch<T>(
  path: string,
  body?: unknown,
  options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
): Promise<T> {
  return userApiClient.patch<T>(path, body, options);
}

export function apiDelete<T>(
  path: string,
  options: Omit<ApiRequestOptions, 'method' | 'body'> = {},
): Promise<T> {
  return userApiClient.delete<T>(path, options);
}
