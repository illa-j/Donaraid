# Donaraid — frontend

Next.js 16 landing and marketing site for Donaraid, a platform for 3D AI live
streamers on TikTok Live and YouTube Live. The site includes an interactive 3D
character, a gift-triggered live demo, a pay-as-you-go cost calculator, FAQ,
waitlist and company/legal pages.

## Getting started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Production URLs default to `https://donadroid.cc`. Override with
`NEXT_PUBLIC_SITE_URL` when deploying elsewhere (for example
`NEXT_PUBLIC_SITE_URL=https://staging.donadroid.cc`). Canonical URLs, Open Graph
metadata, `robots.txt`, `sitemap.xml` and JSON-LD use this value.

## Scripts

| Command                | Purpose                                                |
| ---------------------- | ------------------------------------------------------ |
| `npm run dev`          | Start the Turbopack dev server                         |
| `npm run build`        | Production build (standalone output)                   |
| `npm run start`        | Serve the production build                             |
| `npm run lint`         | ESLint (Next.js config + Prettier compatibility)       |
| `npm run format`       | Format with Prettier                                   |
| `npm run format:check` | Verify formatting                                      |
| `npm run typecheck`    | Strict TypeScript check                                |
| `npm test`             | Vitest + Testing Library suite                         |
| `npm run test:watch`   | Vitest in watch mode                                   |
| `npm run qa:axe`       | axe-core audit at 320 / 390 / 768 / 1440 px            |
| `npm run qa:keyboard`  | Keyboard-only desktop and mobile flows with Playwright |

QA scripts use `playwright-core` against `/usr/sbin/google-chrome`. Override
with `CHROME_PATH=/path/to/chrome` and `BASE_URL=http://localhost:3000`, and
start the app before running them.

## Routes

- `/` — landing page with interactive 3D demo, pricing calculator and waitlist
- `/about` — product overview and principles
- `/author/illa-j` — author profile (founder & developer)
- `/contact` — support email and inquiry guidance
- `/editorial-policy` — content standards, corrections and independence
- `/privacy`, `/terms`, `/content-guidelines` — legal and safety pages

## Architecture

```text
src/
├── app/
│   ├── (marketing)/
│   │   ├── _components/
│   │   │   ├── data/       # Copy, pricing, FAQ, gifts, navigation
│   │   │   ├── hooks/      # useInView, useMediaQuery
│   │   │   ├── layout/     # Header, Footer, InfoPage, BottomRobot, rail
│   │   │   ├── sections/   # Hero, LiveDemo, Characters, Pricing, ...
│   │   │   ├── three/      # Lazy Bolt engine, figure, fallback, boundary
│   │   │   └── ui/         # ButtonLink, SectionHeading, Paint, PixelIcon
│   │   ├── page.tsx        # Landing metadata, JSON-LD and composition
│   │   └── about/, author/, contact/, privacy/, terms/, ...
│   ├── fonts/              # Self-hosted Manrope + Press Start 2P WOFF2
│   ├── layout.tsx          # Root metadata, local fonts, OG/Twitter defaults
│   ├── manifest.ts, robots.ts, sitemap.ts, not-found.tsx
├── shared/
│   ├── components/layout/  # Logo
│   ├── lib/                # cx, format, site metadata/author/email constants
│   └── test/               # Vitest setup and browser API mocks
```

### Site configuration

Edit `src/shared/lib/site.ts` for shared facts: site URL fallback, title,
description, author (`illa-j`), support email (`support@donadroid.cc`), dates and
`SOCIAL_PROFILES`. Social entries are placeholders (`href: null`) until the
profiles exist; once a URL is added it appears in the footer and in JSON-LD
`sameAs`.

### 3D runtime

The Three.js engine is lazy-loaded via `useBoltEngine`; each figure receives a
managed canvas that is removed and disposed when the figure is far offscreen.
The hero engine boots after first paint, compact/stream variants use a lower DPR
cap and 30 fps cap, and `prefers-reduced-motion` falls back to static artwork.

### Notes

- The waitlist has no backend: submissions are stored in `localStorage` under
  `donaraid_waitlist`.
- `next.config.ts` sets CSP, HSTS, frame, referrer and permissions headers,
  standalone output and cache headers for characters, icons and OG image.
- `cacheComponents` is enabled; keep render-time values deterministic.
