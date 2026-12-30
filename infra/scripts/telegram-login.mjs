#!/usr/bin/env node
/**
 * Authenticate a local dev user through the real Telegram login endpoint using
 * the TELEGRAM_BOT_TOKEN from infra/.env. The backend responds with HttpOnly
 * session cookies; this script prints them so browser tests can inject them.
 *
 * Usage:
 *   node infra/scripts/telegram-login.mjs
 *   node infra/scripts/telegram-login.mjs --id 900001 --first-name "Dev Creator" --username dev_creator
 *   node infra/scripts/telegram-login.mjs --out /tmp/opencode/donaraid-cookies.json
 */
import {
  describeCookieJar,
  loadInfraEnv,
  loginTelegramUser,
  resolveApiUrl,
  writeJsonFile,
} from './lib/telegram-auth.mjs';

function parseArgs(argv) {
  const options = {};
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (!arg.startsWith('--')) continue;
    const key = arg.slice(2);
    const next = argv[index + 1];
    if (next === undefined || next.startsWith('--')) {
      options[key] = true;
    } else {
      options[key] = next;
      index += 1;
    }
  }
  return options;
}

const args = parseArgs(process.argv.slice(2));
const env = await loadInfraEnv();
const apiUrl = resolveApiUrl(env, args['api-url']);

const { cookieJar } = await loginTelegramUser(apiUrl, env, {
  id: args.id ?? env.get('DEV_TELEGRAM_ID', '900001'),
  firstName: args['first-name'] ?? env.get('DEV_FIRST_NAME', 'Dev Creator'),
  lastName: args['last-name'] ?? env.get('DEV_LAST_NAME', ''),
  username: args.username ?? env.get('DEV_USERNAME', 'dev_creator'),
  languageCode: args['language-code'] ?? env.get('DEV_LANGUAGE_CODE', 'en'),
});

const output = { api_url: apiUrl, ...describeCookieJar(cookieJar) };
if (typeof args.out === 'string') {
  await writeJsonFile(args.out, output);
}
console.log(JSON.stringify(output, null, 2));
