# Frontend data flow, API state and local storage

Architecture map of the Donaraid frontend after the REST API + cookie session
migration. Diagrams follow the IncidentFlow / GitDiagram style: grouped
subsystems, file-labelled components, directional labelled edges, clickable
source links and a component/connection inventory.

## Architecture diagram

```mermaid
flowchart TD

node_creator(("Creator / OBS browser source"))

subgraph group_ui["UI layer · thin routes and feature components"]
  node_routes["Dashboard routes<br/>page.tsx <= 200 lines<br/>[dashboard/**/page.tsx]"]
  node_auth_panel["AuthPanel<br/>OAuth start links<br/>[marketing/_components/auth/AuthPanel.tsx]"]
  node_gate["DashboardAuthGate + runtime<br/>session gate + bootstrap + demo ticker<br/>[DashboardAuthGate.tsx, DashboardRuntimeProvider.tsx]"]
  node_forms["RHF forms + Zod schemas<br/>[forms.ts, schemas.ts]"]
  node_editor["OverlaySceneEditor sections<br/>local scene settings<br/>[overlay-editor/*]"]
  node_overlay_view["OverlayView<br/>public snapshot + WS socket<br/>[overlay/[token]/OverlayView.tsx]"]
  node_runtime["DashboardRuntimeProvider<br/>advances demo generations + test events<br/>[DashboardRuntimeProvider.tsx]"]
end

subgraph group_query["Server state · TanStack Query"]
  node_query_keys["queryKeys + queryOptions<br/>[api/queries.ts]"]
  node_selectors["Domain selector hooks<br/>useUser · useWallet · useCharacters …<br/>[_lib/selectors.ts]"]
  node_mutations["Mutation hooks<br/>profile · CRUD · membership · sessions<br/>[api/mutations.ts]"]
  node_dto["Zod DTO schemas + adapters<br/>API snake_case -> UI models<br/>[api/schemas.ts, api/adapters.ts]"]
  node_pub_query["Public overlay query<br/>GET /public/overlays/:token<br/>[api/queries.ts]"]
end

subgraph group_transport["Transport · same-origin fetch"]
  node_client["apiRequest<br/>credentials include · X-CSRF-Token<br/>single-flight refresh · ApiError<br/>[shared/api/client.ts]"]
  node_proxy["Next route proxy<br/>/api/v1/[...path] · keeps Set-Cookie<br/>[app/api/v1/[...path]/route.ts]"]
  node_ws["Public overlay WebSocket<br/>snapshot + ping/pong + reconnect<br/>[overlay/[token]/OverlayView.tsx]"]
end

subgraph group_backend["Donaraid API · FastAPI"]
  node_api["REST /api/v1<br/>cookie session + CSRF middleware"]
  node_public_ws["/public/overlays/:token/ws"]
end

subgraph group_local["Browser-local state"]
  node_overlay_settings[("overlay settings store<br/>localStorage donaraid_overlay_settings_v1<br/>[_lib/overlay-settings-store.ts]")]
  node_media[("IndexedDB media<br/>images / videos<br/>[overlay/_lib/media-store.ts]")]
  node_demo_gen[("demo generations<br/>localStorage · RunPod pending<br/>[_lib/demo-generations-store.ts]")]
  node_demo_live[("test event simulation<br/>localStorage · live pipeline pending<br/>[_lib/demo-live-store.ts]")]
  node_preview["postMessage preview bridge<br/>preview-event / preview-clip<br/>[usePreviewController.ts, preview-message-builders.ts, preview-event.ts]"]
end

node_creator -->|"opens marketing auth page"| node_auth_panel
node_auth_panel -->|"plain link to OAuth start"| node_proxy
node_creator -->|"opens dashboard routes"| node_routes
node_routes -->|"composes"| node_forms
node_routes -->|"composes"| node_editor
node_gate -->|"GET /users/me session check"| node_query_keys
node_gate -->|"bootstrap prefetch"| node_query_keys
node_routes -->|"read hooks"| node_selectors
node_routes -->|"mutations"| node_mutations
node_editor -->|"mutations + local settings"| node_mutations
node_editor -->|"updateOverlaySettingsWith"| node_overlay_settings
node_editor -.->|"postMessage preview-event / preview-clip"| node_overlay_view
node_overlay_view -->|"snapshot query"| node_pub_query
node_overlay_view -->|"WS snapshot + heartbeat"| node_ws
node_overlay_view -->|"scene settings + media"| node_overlay_settings
node_overlay_view -->|"blob URLs"| node_media
node_runtime -->|"advanceDemoGenerations / advanceDemoLiveEvents"| node_demo_gen
node_runtime -->|"advance / active sessions"| node_demo_live
node_runtime -->|"create character / animation after demo job"| node_mutations
node_selectors -->|"read cached queries + merge demo events"| node_query_keys
node_selectors -->|"read slices"| node_overlay_settings
node_selectors -->|"merge local test events"| node_demo_live
node_mutations -->|"invalidate / setQueryData / optimistic"| node_query_keys
node_query_keys -->|"queryFn"| node_dto
node_dto -->|"parse & adapt"| node_client
node_mutations -->|"mutateAsync"| node_client
node_client -->|"fetch(credentials: include, X-CSRF-Token)"| node_proxy
node_proxy -->|"forwards Cookie + Set-Cookie"| node_api
node_ws -->|"ws snapshot + ping/pong"| node_public_ws
node_api -->|"JSON DTO"| node_proxy
node_proxy -->|"JSON DTO"| node_client

click node_routes "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/page.tsx"
click node_auth_panel "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(marketing)/_components/auth/AuthPanel.tsx"
click node_gate "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/DashboardAuthGate.tsx"
click node_forms "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/schemas.ts"
click node_editor "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/OverlaySceneEditor.tsx"
click node_overlay_view "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/overlay/%5Btoken%5D/OverlayView.tsx"
click node_runtime "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/DashboardRuntimeProvider.tsx"
click node_query_keys "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/queries.ts"
click node_selectors "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/selectors.ts"
click node_mutations "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/mutations.ts"
click node_dto "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/adapters.ts"
click node_pub_query "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/queries.ts"
click node_client "https://github.com/illa-j/Donaraid/blob/main/frontend/src/shared/api/client.ts"
click node_proxy "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/api/v1/%5B...path%5D/route.ts"
click node_overlay_settings "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/overlay-settings-store.ts"
click node_media "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/overlay/_lib/media-store.ts"
click node_demo_gen "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/demo-generations-store.ts"
click node_demo_live "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/demo-live-store.ts"
click node_preview "https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/usePreviewController.ts"

classDef toneNeutral fill:#f8fafc,stroke:#334155,stroke-width:1.5px,color:#0f172a
classDef toneBlue fill:#dbeafe,stroke:#2563eb,stroke-width:1.5px,color:#172554
classDef toneAmber fill:#fef3c7,stroke:#d97706,stroke-width:1.5px,color:#78350f
classDef toneMint fill:#dcfce7,stroke:#16a34a,stroke-width:1.5px,color:#14532d
classDef toneRose fill:#ffe4e6,stroke:#e11d48,stroke-width:1.5px,color:#881337
classDef toneIndigo fill:#e0e7ff,stroke:#4f46e5,stroke-width:1.5px,color:#312e81
classDef toneTeal fill:#ccfbf1,stroke:#0f766e,stroke-width:1.5px,color:#134e4a
class node_creator toneIndigo
class node_routes,node_auth_panel,node_gate,node_forms,node_editor,node_overlay_view toneBlue
class node_query_keys,node_selectors,node_mutations,node_dto,node_pub_query toneAmber
class node_client,node_proxy,node_ws toneTeal
class node_local,node_media,node_demo_gen,node_demo_live,node_preview toneMint
class node_api,node_public_ws toneRose
```

## Auth and request flow

```mermaid
sequenceDiagram
  actor Creator
  participant UI as AuthPanel / DashboardAuthGate
  participant Client as apiRequest
  participant Proxy as Next /api/v1 proxy
  participant API as FastAPI

  Creator->>UI: Click Continue with Google / Telegram
  UI->>Proxy: Navigate /users/auth/{provider}/start
  Proxy->>API: GET start (manual redirect)
  API-->>Proxy: 302 provider + Set-Cookie donaraid_oauth_state
  Proxy-->>UI: 302 + Set-Cookie (browser stores)
  Creator->>API: Complete OAuth at provider
  API-->>UI: 302 FRONTEND_AUTH_SUCCESS_URL + HttpOnly session cookies
  UI->>Client: Mount dashboard, GET /users/me
  Client->>Proxy: GET /api/v1/users/me (credentials include)
  Proxy->>API: Forward Cookie
  API-->>Proxy: User DTO or 401
  alt Access token expired
    Client->>Client: single-flight refresh promise
    Client->>Proxy: POST /users/auth/refresh + X-CSRF-Token
    Proxy->>API: Forward refresh cookie + CSRF
    API-->>Client: 204 + rotated Set-Cookie
    Client->>Proxy: Retry original request once
  end
  Client-->>UI: User DTO -> bootstrap queries -> dashboard shell
```

## Components

### Routes, shell and auth

- [Dashboard layout](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/layout.tsx>): `QueryProvider` lives in the root layout; dashboard wraps `DashboardAuthGate` → `DashboardRuntimeProvider` → `DashboardShell`.
- [DashboardAuthGate](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/DashboardAuthGate.tsx>): validates `GET /users/me`, listens for `donaraid:session-expired`, renders session/bootstrap loading + API error states, redirects unauthenticated users to `/sign-in`.
- [DashboardRuntimeProvider](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/DashboardRuntimeProvider.tsx>): 300 ms ticker for isolated demo stores; when a demo generation reaches `completed`, creates the real character/animation through the API and invalidates queries.
- [AuthPanel](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(marketing)/_components/auth/AuthPanel.tsx>): plain links to `/api/v1/users/auth/google/start` and `/api/v1/users/auth/telegram/start` (overridable via `NEXT_PUBLIC_AUTH_*_URL`).
- [SidebarProfile](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/shell/SidebarProfile.tsx>): shows current user, calls `POST /users/auth/logout`, clears the QueryClient and redirects to `/sign-in`.

### API and query layer

- [api client](https://github.com/illa-j/Donaraid/blob/main/frontend/src/shared/api/client.ts): native `fetch`, `credentials: 'include'`, `X-CSRF-Token` from `donaraid_csrf` for mutations, single-flight `POST /users/auth/refresh` on 401, `ApiError` with FastAPI field errors, query serialization.
- [Next proxy](https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/api/v1/%5B...path%5D/route.ts): forwards `/api/v1/**` to `API_INTERNAL_URL`, keeps `Cookie`, appends all `Set-Cookie` headers individually, preserves redirects (OAuth start/callback), returns 502 on upstream failure.
- [query options / keys](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/queries.ts>): `me`, `wallet`, `transactions`, `payments`, `characters`, `animations`, `collections`, `generations`, `channels`, `overlays`, `sessions`, `triggers`, `live-events`, public overlay.
- [DTO schemas](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/schemas.ts>) + [adapters](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/adapters.ts>): Zod validation at the API boundary; UI models keep existing field names (`telegram_linked`, `Overlay.settings`, etc.).
- [mutations](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/api/mutations.ts>): profile, provider unlink/logout, Stars invoice, character/animation/collection/channel/overlay/trigger/session CRUD, collection membership with optimistic `character_ids` updates and rollback; targeted invalidation plus `queryKeys.dashboard` for cascades.
- [selectors](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/selectors.ts>): memoized domain hooks over query cache + local demo stores; overlay slice hooks use `useSyncExternalStore` on the local settings store.

### Overlay editor and runtime

- [OverlaySceneEditor](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/OverlaySceneEditor.tsx>): metadata from `GET /users/me/overlays`, scene settings from local store with stable `updateOverlaySettingsWith` updater; composes [OverlayEditorControls](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/OverlayEditorControls.tsx>) and [useOverlayEditorActions](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/useOverlayEditorActions.ts>) so section callbacks stay referentially stable.
- [overlay settings store](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/overlay-settings-store.ts>): `localStorage` keyed by overlay id; one-time import of legacy `donaraid_dashboard_v1.overlays[].settings` (including token aliases); preserves unchanged slice references for memoized sections.
- [AdvancedSection](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/AdvancedSection.tsx>): export/import/reset operates on the local settings store; uploaded media stays in IndexedDB (`media-store.ts`).
- [BackgroundCustomControls](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/BackgroundCustomControls.tsx>): mode picker plus per-mode controls (`overlay-editor/background/{Solid,Gradient,Image,Video}BackgroundControls.tsx`, shared `BackgroundUrlField.tsx`).
- [PreviewEventsSection](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/PreviewEventsSection.tsx>): platform toggle, preset grid, notice and custom-event form (`PreviewEventPlatformToggle.tsx`, `PreviewEventPresets.tsx`, `PreviewNotice.tsx`, `CustomPreviewEventForm.tsx`); [usePreviewController](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/usePreviewController.ts>) binds selector data to `usePreviewControls.ts` (preview UI state + iframe postMessage) and `preview-message-builders.ts` (message resolution), posting `donaraid:preview-event` / `donaraid:preview-clip` to the editor iframe; preview messages carry resolved trigger/animation snapshots because the public overlay API intentionally exposes only character + animations.
- [EventReactionsSection](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_components/overlay-editor/EventReactionsSection.tsx>): event-type defaults (`EventTypeReactionRow.tsx`) and per-trigger overrides (`TriggerReactionRow.tsx`) share `ReactionPicker`.
- [OverlayView](https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/overlay/%5Btoken%5D/OverlayView.tsx): `GET /public/overlays/:token`, WebSocket `/api/v1/public/overlays/:token/ws` (snapshot updates query cache, heartbeat `ping → pong`, exponential reconnect, close code 1008 invalidates), 404/inactive states, periodic refetch.
- [OverlayLiveView](https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/overlay/%5Btoken%5D/_components/OverlayLiveView.tsx): merges public snapshot character/animations with local scene settings and local simulated test events via `useDemoLiveHighlight.ts`, `usePreviewSequence.ts` and `overlay-live-utils.ts`; renders memoized [OverlayScene](https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/overlay/_components/OverlayScene.tsx), which composes `OverlayBackgroundLayer.tsx`, `OverlayBubble.tsx`, `OverlayIdleChip.tsx`, `OverlayCharacter`, `AmbientEffects`, `EventEffects` and `useOverlaySceneEffects.ts`.

### Dashboard feature components

- [TriggersPageClient](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/triggers/_components/TriggersPageClient.tsx>): page orchestrator split into `useTriggerEditor.ts` (editing state, toggle/delete/edit mutations), `trigger-list-utils.ts` (filter/sort), `TriggerRulesSection.tsx` (filters + cards) and `TriggerEditorPanel.tsx`; [TriggerForm](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/triggers/_components/TriggerForm.tsx>) delegates validation/input/output to `trigger-form-utils.ts`, `useTriggerFormSubmit.ts`, `TriggerFormEmptyState.tsx`, `TriggerTargetFields.tsx` (+ `TriggerEventKeyField.tsx`) and `TriggerActionFields.tsx`.
- [GoLiveForm](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/live/_components/GoLiveForm.tsx>): RHF/Zod form split into `golive/GoLiveWarnings.tsx`, `golive/GoLiveTargetFields.tsx`, `golive/GoLiveSummaryCard.tsx` and `golive/useGoLiveSubmit.ts`.
- [TestEventPanel](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/live/_components/TestEventPanel.tsx>): demo event form split into `useTestEventForm.ts` (RHF state + preset/key sync), `test-event-utils.ts` (input/result mapping), `TestEventPresets.tsx`, `TestEventResultMessage.tsx`, `TestEventMatchPreview.tsx` and [TestEventFields](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/live/_components/TestEventFields.tsx>) → `test-event/TestEventBaseFields.tsx` / `TestEventMoneyFields.tsx`.
- [OverlayCard](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/overlays/_components/OverlayCard.tsx>): card split into `overlay-card/useOverlayCardActions.ts` (toggle/rotate/delete/copy state) and `OverlayCardHeader.tsx`, `OverlayTargetCharacter.tsx`, `OverlaySourceUrl.tsx`.
- [CharacterAnimationsCard](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/dashboard/characters/%5Bid%5D/_components/CharacterAnimationsCard.tsx>): card split into `character-animations/CharacterAnimationList.tsx`, `AnimationGeneratorInlineForm.tsx` and `CharacterGenerationJobs.tsx`.

### Local demo boundaries (remaining backend work)

- [demo generations store](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/demo-generations-store.ts>): `pending → queued → processing → completed` timing in the browser; completion calls `POST /users/me/characters` or `/animations` (RunPod worker + credit debit are not connected yet).
- [demo live store](<https://github.com/illa-j/Donaraid/blob/main/frontend/src/app/(dashboard)/_lib/demo-live-store.ts>): simulates the TestEventPanel webhook, trigger matching, cooldown, duplicate IDs and queue timing (`received → queued → played/failed`), persisted in `localStorage` so the overlay preview can consume events; real API live events are read-only until TikTok/YouTube ingestion and WebSocket event push exist.
- API-backed live resources already use real endpoints: `GET /users/me/live-events`, `GET /users/me/stream-sessions`, `POST/PATCH /users/me/stream-sessions`, `GET /public/overlays/:token`.

## Connections

- Auth: `AuthPanel` → proxy → `GET /users/auth/{provider}/start` → provider → callback → `FRONTEND_AUTH_SUCCESS_URL`; session state is cookie-only (`donaraid_access`, `donaraid_refresh`, `donaraid_csrf`), no tokens in JS.
- Client → proxy → API: all dashboard resources are read via TanStack Query (`useQuery`) and mutated via mutation hooks (`useMutation`); every mutation sends `credentials: 'include'` and `X-CSRF-Token` read from `donaraid_csrf`.
- Cache invalidation: profile updates set `me`; resource mutations invalidate their query keys; deletes/cascades invalidate the whole `['dashboard']` tree; collection membership patches `character_ids` optimistically before refetch.
- Local settings: `OverlaySceneEditor` writes scene JSON to `donaraid_overlay_settings_v1`; slider/background/theme changes re-render only subscribed slice hooks; legacy settings migrate from `donaraid_dashboard_v1` once.
- Public overlay: `OverlayView` fetches snapshot via proxy, upgrades via direct WebSocket (`NEXT_PUBLIC_WS_ORIGIN`, CSP `connect-src`), and renders local preview events / local test events without mutating server data.
- Remaining demo adapters: generations depend on RunPod worker/credits; live test events and overlay reactions depend on TikTok/YouTube ingestion + event push. Both are isolated behind browser stores and can be replaced without touching the Query cache layer.
