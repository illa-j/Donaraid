# Donaraid TikTok Live Connector

Браузерне розширення (Manifest V3, Chromium: Chrome / Edge / Brave), яке
спостерігає за чатом TikTok Live і надсилає подарунки та підписки в Donaraid
як live-події. Воно **не** читає пароль чи сесію TikTok і не пише в чат —
лише читає публічні повідомлення на відкритій вкладці ефіру.

## Для користувача

1. Встановити розширення:
   - зібрати zip: `./extension/build.sh`;
   - або `chrome://extensions` → увімкнути Developer mode → **Load unpacked** → вибрати папку `extension/` (поки немає в Chrome Web Store).
2. У Donaraid відкрити **Live studio → TikTok Live extension**, вибрати
   overlay з TikTok Live каналом і натиснути **Generate pairing code**.
3. Відкрити popup розширення, ввести код (вигляду `ABCD-EFGH`) і натиснути
   **Connect**. Потрібен доступ до API-хоста, який вказаний у полі
   `API base URL` (за замовчуванням `http://localhost:8000/api/v1`).
4. Відкрити свій TikTok Live в тій самій вкладці браузера. Іконка розширення
   покаже `LIVE`, а popup — статус і кількість надісланих подій.

Вкладку TikTok Live треба тримати відкритою під час ефіру — події беруться з
DOM саме цієї вкладки.

## Як це працює

```text
TikTok Live tab
  └─ content.js (+ lib/catalog.js, lib/tiktok-parser.js)
       MutationObserver на чаті → парсинг gift/follow
       → background.js (черга в chrome.storage.local, retry)
       → POST /api/v1/live/ingest  (X-Ingest-Token: extension token)
  → LiveEventService → тригери → OverlayAction → WebSocket overlay
```

- Pairing: дашборд створює одноразовий код (`POST /users/me/live-extensions/pairing-codes`,
  TTL 10 хв, зберігається hash у Redis), розширення обмінює його на
  довготривалий scoped-токен (`POST /live/extension/pair`).
- Токен прив'язаний до конкретного overlay, зберігається тільки хеш
  (`live_extension_connections`), відкликати можна в дашборді.
- Події без `event_id` отримують випадковий ID; дублікати на бекенді
  дедуплікуються по `(overlay_id, external_event_id)`.
- Каталог подій повертається бекендом при pairing і зберігається розширенням:
  `rose (1 coin)`, `tiktok (5 coins)`, `galaxy (1000 coins)`, `follow`
  + локалізовані аліаси (укр./рос./кит.).
- `paid_follow` розширення не надсилає: у TikTok Live це не окремі
  повідомлення чату в тому форматі, у якому їх можна надійно замапити —
  тип лишається доступним для ручного ingest і test events.

## Архітектура і безпека

- **Межі модулів.** Content script (`content.js` + `lib/`) ніколи не ходить у
  мережу напряму і не знає про Chrome storage; уся мережа — у background
  service worker і popup. Парсер (`lib/tiktok-parser.js`) — чиста функція від
  DOM-елемента, без залежностей від Chrome APIs.
- **Outbox.** Черга офлайн-подій живе в `lib/outbox.js`: при переповненні
  (100 подій) найстаріші відкидаються і рахуються в `droppedCount`
  (видно в popup). Retryable помилка зберігає поточну подію та весь хвіст
  черги; не-retryable відмова бекенду дропає тільки одну подію.
- **Дедуплікація.** Повторне рендерання того самого рядка чату не створює
  подій повторно — `lib/dedup.js` тримає сигнатури елементів у WeakMap;
  зміна тексту (зростання комбо) рахується новим повідомленням.
- **Sender validation.** Background приймає `live-event`/`page-status`
  тільки зі вкладок `https://www.tiktok.com/`, а `disconnect`/`config-updated`
  — тільки зі сторінок самого розширення; зовнішні відправники ігноруються.
- **Токен.** Pairing-токен лежить у `chrome.storage.local` і переживає
  перезапуск браузера — це усвідомлений компроміс (токен ingest-only,
  прив'язаний до одного overlay, відкликається в дашборді). Токен ніколи не
  логується і не показується в UI; це перевіряють архітектурні тести.
- **Permissions.** `storage` + `alarms` завжди; хости — тільки TikTok і
  локальний API, production API-хост запитується окремо при pairing.
- **DOM TikTok.** Парсер читає лише `textContent` і посилання на профіль;
  жодного `innerHTML`/`eval`. DOM-фікстури репрезентативної розмітки чату
  лежать у `tests/fixtures/tiktok-chat.html`.

## Якість і CI

```bash
cd extension
npm ci
npm run check   # node --check усіх JS
npm test        # parser + outbox + dedup + fixtures + architecture tests
./build.sh      # zip-артефакт без node_modules і тестів
```

Архітектурні тести (`tests/architecture.test.cjs`) забороняють мережеві
виклики в content script, інʼєкції коду, логування токена і стежать за
паритетом fallback-каталогу з бекендом. У CI це робить
`.github/workflows/extension-ci.yml`.

Для Chrome Web Store потрібні privacy policy (розширення читає публічні
події ефіру і надсилає їх у Donaraid), обґрунтування дозволів і
single-purpose опис; remote code у розширенні немає.

Коли TikTok змінює розмітку чату, парсер треба оновити (селектори в
`lib/tiktok-parser.js`). Для локальної розробки:

```bash
node --test extension/tests/parser.test.cjs
./extension/build.sh   # zip для Load unpacked / Web Store
```

Бекенд-нотатки: pairing-коди в Redis (`adapters/redis/extension_pairing.py`),
токени підключень у БД, каталог — `backend/src/domain/constants/live_extension.py`.
Pairing і ingest мають окремі rate limit-и в security guard.
