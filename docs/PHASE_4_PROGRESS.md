# Phase 4 — Shared Frontend and Telegram Mini App

Status: implementation slice and mocked browser automation are implemented on stacked Draft PRs #7 and #8. PR #8 now includes a committed npm v3 lockfile and installs frontend dependencies with `npm ci`. Current code head `7e29a1fc39204c43d19d19bac410c106fe53f194` passed CI run `50838274541` and dependency audit run `50838274502`. This is code-verified, not provider-accepted or production-ready.

## Implemented

- React + TypeScript + Vite application under `frontend/`.
- Shared responsive workspace shell for independent browser and Telegram Mini App environments.
- Google Identity Services login flow using a backend-issued one-time nonce.
- Browser refresh uses the backend HttpOnly refresh cookie and CSRF header; a dedicated CSRF bootstrap endpoint supports the allowed same-site frontend origin. Access tokens remain memory-only.
- Active browser and Mini App sessions rotate refresh tokens automatically after an API 401 response. Concurrent 401 responses share one in-flight rotation so a single-use refresh token is not submitted more than once.
- Telegram Mini App login sends Google ID token and raw Telegram initData together; Mini App refresh token remains memory-only.
- Shared account profile, language preference update, session inventory and per-session/all-session revocation.
- UI forms and result rendering for all 13 Phase 3 calculation tools.
- Persian/English navigation, calculator names/descriptions/field labels, RTL/LTR direction and document language metadata.
- Persian result presentation for all 13 calculator tool identifiers: output labels, formula descriptions, known step prefixes, current engine warnings/assumptions and the preliminary disclaimer. The calculation engine remains locale-neutral. Unrecognized future engine text can still fall back to English.
- Telegram safe-area viewport support, keyboard focus indicators and reduced-motion styling.
- Playwright browser E2E suite: unauthenticated access gate, mocked nonce-based browser login, authenticated rectangle calculation, Persian RTL shell, paint-calculator request contract/result rendering, Persian calculator-result localization, browser refresh-cookie restore, 401 refresh/retry, and concurrent expired requests sharing exactly one refresh rotation.
- Frontend dependency lockfile: committed `frontend/package-lock.json` (lockfile version 3); CI uses `npm ci` and keys the npm cache from the lockfile.
- Frontend CI typecheck/build, npm audit and Playwright Chromium E2E job. The Playwright job is pinned to Ubuntu 24.04 because Playwright 1.56.1 does not support the Ubuntu 26.04 runner image used by the then-current `ubuntu-latest`.
- Static build output can be deployed independently; backend and data services remain separate.

## Verification

- Current PR #8 head `7e29a1fc39204c43d19d19bac410c106fe53f194` passed CI run `50838274541`: frontend `npm ci`, npm audit, TypeScript typecheck, Vite production build, Playwright Chromium installation and browser E2E; backend Ruff, mypy, Alembic/PostgreSQL migration, pytest and Docker build.
- Dependency audit run `50838274502` passed on the same head.
- The Vite dependency is pinned to 6.4.6 after npm audit identified critical advisories affecting Vite versions through 6.4.5.
- A Playwright regression test asserts two simultaneous protected requests with expired access credentials result in four calculation attempts (two 401s plus two retries) but exactly one refresh request.
- Backend PR #5 tests that an in-progress Telegram update receives retryable HTTP 503 rather than being acknowledged as a completed duplicate. Its five-minute claim lease supports recovery after a worker crash.
- Automated checks remain distinct from live provider, browser cookie, Telegram client, visual, accessibility and production acceptance.

## Not implemented or not verified

- No Google OAuth client ID, authorized origins or backend CORS production origins were provisioned.
- No staging API/domain, final same-site cookie topology, BotFather Mini App URL or dedicated test bot was configured.
- No live Google sign-in, browser refresh-cookie round trip, Telegram Mini App sign-in, Telegram API or mobile-device acceptance was run.
- Persian result presentation uses a frontend translation catalogue keyed by stable calculator IDs and output keys. Any future backend-added warning, assumption, formula or step format not covered by the catalogue may still fall back to English; add translations and regression cases when the engine contract evolves.
- Visual QA and accessibility audit remain outstanding.
- Browser refresh requires a same-site deployment topology and matching backend CORS allowlist. The default `*.github.io` plus a separately hosted API topology is not supported for this cookie-refresh design; use a same-site custom domain and test it before launch.
- The authenticated browser/Mini App frontend has not been deployed as a usable public application. The separate Render static landing/preview site is live; it does not host the authenticated workspace.
- Mini App refresh tokens are memory-only; after a page reload the user signs in again.
- Account deletion UI is intentionally not exposed; future project/file deletion orchestration must be complete before enabling it.

## Phase gate

The Phase 4 source implementation is integrated into `main`; the old stacked PR status is historical. Remaining gates are real Google/Telegram provider acceptance, deployed same-origin cookie/CSRF verification, Telegram client testing, visual/accessibility review and independent security review. Do not equate mocked browser tests with live acceptance.
