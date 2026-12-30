import { createHash, createHmac } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const API_URL = (process.env.E2E_API_URL ?? 'http://127.0.0.1:8000').replace(
  /\/+$/,
  '',
);
const BASE_URL = (process.env.E2E_BASE_URL ?? 'http://localhost:3100').replace(
  /\/+$/,
  '',
);
const BOT_TOKEN =
  process.env.E2E_TELEGRAM_BOT_TOKEN ?? '123456:local-dev-telegram-bot-token';

function signTelegramPayload(payload: Record<string, string>): string {
  const fields = Object.fromEntries(
    Object.entries(payload).map(([key, value]) => [key, String(value)]),
  );
  const checkString = Object.keys(fields)
    .sort()
    .map((key) => `${key}=${fields[key]}`)
    .join('\n');
  const secret = createHash('sha256').update(BOT_TOKEN).digest();
  return createHmac('sha256', secret).update(checkString).digest('hex');
}

export default async function globalSetup(): Promise<void> {
  const payload = {
    id: process.env.E2E_TELEGRAM_ID ?? '900001',
    first_name: process.env.E2E_FIRST_NAME ?? 'Dev Creator',
    username: process.env.E2E_USERNAME ?? 'dev_creator',
    language_code: 'en',
    auth_date: String(Math.floor(Date.now() / 1000)),
  };
  const response = await fetch(`${API_URL}/api/v1/users/auth/telegram`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      ...payload,
      id: Number(payload.id),
      auth_date: Number(payload.auth_date),
      hash: signTelegramPayload(payload),
    }),
  });
  if (response.status !== 204) {
    const body = await response.text();
    throw new Error(
      `E2E login failed (${response.status}) at ${API_URL}: ${body}`,
    );
  }

  const target = new URL(BASE_URL);
  const cookies: Array<{
    name: string;
    value: string;
    domain: string;
    path: string;
    httpOnly: boolean;
    secure: boolean;
    expires: number;
    sameSite: 'Lax' | 'Strict' | 'None';
  }> = [];
  for (const header of response.headers.getSetCookie()) {
    const [pair, ...attributes] = header.split(';');
    if (!pair) continue;
    const separator = pair.indexOf('=');
    if (separator === -1) continue;
    const name = pair.slice(0, separator).trim();
    const value = pair.slice(separator + 1).trim();
    const pathAttribute = attributes.find((item) =>
      item.trim().toLowerCase().startsWith('path='),
    );
    const httpOnly = attributes.some(
      (item) => item.trim().toLowerCase() === 'httponly',
    );
    const sameSiteAttribute = attributes.find((item) =>
      item.trim().toLowerCase().startsWith('samesite='),
    );
    const sameSite =
      sameSiteAttribute?.split('=')[1]?.toLowerCase() === 'none'
        ? 'None'
        : sameSiteAttribute?.split('=')[1]?.toLowerCase() === 'strict'
          ? 'Strict'
          : 'Lax';
    cookies.push({
      name,
      value,
      domain: target.hostname,
      path: pathAttribute?.split('=')[1]?.trim() || '/',
      httpOnly,
      secure: false,
      expires: -1,
      sameSite: sameSite as 'Lax' | 'Strict' | 'None',
    });
  }

  const state = { cookies, origins: [] };
  const authDir = path.resolve(process.cwd(), 'e2e/.auth');
  await mkdir(authDir, { recursive: true });
  await writeFile(
    path.join(authDir, 'state.json'),
    `${JSON.stringify(state, null, 2)}\n`,
  );
}
