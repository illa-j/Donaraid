import { createHash, createHmac } from 'node:crypto';
import { access, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_ENV_PATH = path.resolve(HERE, '../../env/dev.env');
const LEGACY_ENV_PATH = path.resolve(HERE, '../../.env');

async function readEnvFile(envPath) {
  let raw = '';
  try {
    raw = await readFile(envPath, 'utf8');
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }

  const values = {};
  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;
    const separator = trimmed.indexOf('=');
    if (separator === -1) continue;
    const key = trimmed.slice(0, separator).trim();
    let value = trimmed.slice(separator + 1).trim();
    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      value = value.slice(1, -1);
    }
    values[key] = value;
  }
  return values;
}

async function resolveEnvPath(envPath) {
  if (envPath) return envPath;
  const requested = process.env.INFRA_ENV_FILE || DEFAULT_ENV_PATH;
  try {
    await access(requested);
    return requested;
  } catch (error) {
    if (error.code !== 'ENOENT' || requested !== DEFAULT_ENV_PATH) {
      throw error;
    }
    return LEGACY_ENV_PATH;
  }
}

/** Load infra/env/dev.env (or INFRA_ENV_FILE) with process.env taking precedence. */
export async function loadInfraEnv(envPath) {
  const resolvedPath = await resolveEnvPath(envPath);
  const fileValues = await readEnvFile(resolvedPath);
  return {
    get(key, fallback = '') {
      const processValue = process.env[key];
      if (processValue !== undefined) return processValue;
      const fileValue = fileValues[key];
      return fileValue !== undefined ? fileValue : fallback;
    },
  };
}

export function resolveApiUrl(env, override) {
  const explicit = override || env.get('API_URL');
  if (explicit) return explicit.replace(/\/+$/, '');
  const port = env.get('API_HOST_PORT', '8000');
  return `http://127.0.0.1:${port}`;
}

/**
 * Sign a Telegram Login payload exactly like Telegram does:
 * HMAC-SHA256(data_check_string, SHA256(bot_token)).
 */
export function signTelegramPayload(input, botToken) {
  if (!botToken) {
    throw new Error(
      'TELEGRAM_BOT_TOKEN is empty; Telegram login cannot be signed.',
    );
  }

  const payload = {
    id: Number(input.id),
    first_name: input.firstName,
    auth_date:
      input.authDate != null
        ? Number(input.authDate)
        : Math.floor(Date.now() / 1000),
  };
  for (const [target, source] of [
    ['last_name', input.lastName],
    ['username', input.username],
    ['language_code', input.languageCode],
    ['photo_url', input.photoUrl],
  ]) {
    if (source !== undefined && source !== null && source !== '') {
      payload[target] = source;
    }
  }

  if (!Number.isInteger(payload.id) || payload.id <= 0) {
    throw new Error('Telegram id must be a positive integer.');
  }
  if (!payload.first_name) {
    throw new Error('Telegram first name is required.');
  }

  const fields = Object.fromEntries(
    Object.entries(payload).map(([key, value]) => [key, String(value)]),
  );
  const checkString = Object.keys(fields)
    .sort()
    .map((key) => `${key}=${fields[key]}`)
    .join('\n');
  const secretKey = createHash('sha256').update(botToken).digest();
  const hash = createHmac('sha256', secretKey)
    .update(checkString)
    .digest('hex');

  return { ...payload, hash };
}

export class ApiError extends Error {
  constructor(status, body, path) {
    const detail =
      body && typeof body === 'object' && 'detail' in body
        ? JSON.stringify(body.detail)
        : String(body ?? '');
    super(`API ${status} ${path}: ${detail}`);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

export function createCookieJar() {
  return {};
}

function captureCookies(response, jar) {
  const headers =
    typeof response.headers.getSetCookie === 'function'
      ? response.headers.getSetCookie()
      : [];
  for (const header of headers) {
    const [pair] = header.split(';');
    const separator = pair.indexOf('=');
    if (separator === -1) continue;
    const name = pair.slice(0, separator).trim();
    const value = pair.slice(separator + 1).trim();
    if (!name) continue;
    if (/Max-Age=0/i.test(header)) delete jar[name];
    else jar[name] = value;
  }
}

function cookieHeader(jar) {
  return Object.entries(jar)
    .map(([name, value]) => `${name}=${value}`)
    .join('; ');
}

export function describeCookieJar(jar) {
  return {
    cookies: { ...jar },
    cookie_header: cookieHeader(jar),
    csrf_token: jar.donaraid_csrf ?? null,
  };
}

export async function apiRequest(
  apiUrl,
  jar,
  requestPath,
  { method = 'GET', body } = {},
) {
  const headers = { accept: 'application/json' };
  if (jar && Object.keys(jar).length > 0) {
    headers.cookie = cookieHeader(jar);
  }
  if (
    jar?.donaraid_csrf &&
    method !== 'GET' &&
    method !== 'HEAD' &&
    method !== 'OPTIONS'
  ) {
    headers['x-csrf-token'] = jar.donaraid_csrf;
  }
  let serialized;
  if (body !== undefined) {
    headers['content-type'] = 'application/json';
    serialized = JSON.stringify(body);
  }

  const response = await fetch(`${apiUrl.replace(/\/+$/, '')}${requestPath}`, {
    method,
    headers,
    body: serialized,
  });
  if (jar) captureCookies(response, jar);

  if (response.status === 204) return null;

  const contentType = response.headers.get('content-type') ?? '';
  const data = contentType.includes('application/json')
    ? await response.json()
    : await response.text();
  if (!response.ok) {
    throw new ApiError(response.status, data, requestPath);
  }
  return data;
}

export async function loginTelegramUser(apiUrl, env, options = {}) {
  const jar = createCookieJar();
  const payload = signTelegramPayload(
    {
      id: options.id ?? env.get('DEV_TELEGRAM_ID', '900001'),
      firstName: options.firstName ?? env.get('DEV_FIRST_NAME', 'Dev Creator'),
      lastName: options.lastName ?? env.get('DEV_LAST_NAME', ''),
      username: options.username ?? env.get('DEV_USERNAME', 'dev_creator'),
      languageCode: options.languageCode ?? env.get('DEV_LANGUAGE_CODE', 'en'),
    },
    env.get('TELEGRAM_BOT_TOKEN'),
  );
  await apiRequest(apiUrl, jar, '/api/v1/users/auth/telegram', {
    method: 'POST',
    body: payload,
  });
  return { cookieJar: jar, payload };
}

export async function writeJsonFile(filePath, data) {
  await writeFile(filePath, `${JSON.stringify(data, null, 2)}\n`, {
    mode: 0o600,
  });
}
