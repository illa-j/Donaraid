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

Коли TikTok змінює розмітку чату, парсер треба оновити (селектори в
`lib/tiktok-parser.js`). Для локальної розробки:

```bash
node --test extension/tests/parser.test.cjs
./extension/build.sh   # zip для Load unpacked / Web Store
```

Бекенд-нотатки: pairing-коди в Redis (`adapters/redis/extension_pairing.py`),
токени підключень у БД, каталог — `backend/src/domain/constants/live_extension.py`.
Pairing і ingest мають окремі rate limit-и в security guard.
