# Phase 4 — Shared Frontend and Telegram Mini App

Status: implementation slice and mocked browser automation are implemented on stacked Draft PRs #7 and #8. Current PR #8 adds a single-flight refresh guard, a concurrent-refresh Playwright regression test, an npm dependency audit, and a Vite security update. Fresh CI is required for the latest head. This is code-verified only after those checks pass, not provider-accepted or production-ready.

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
- Frontend CI typecheck/build and Playwright Chromium E2E job. The Playwright job is pinned to Ubuntu 24.04 because Playwright 1.56.1 does not support the Ubuntu 26.04 runner image used by the then-current `ubuntu-latest`.
- Static build output can be deployed independently; backend and data services remain separate.

## Verification

- Previous PR #8 head `1d6e155a39217ec6cae1accda5b347ebaad9ae3f` passed CI and dependency audit before the latest concurrency and npm-audit changes.
- The current PR #8 head updates the Vite dependency from 6.4.1 to 6.4.6 after npm audit identified critical advisories affecting Vite versions through 6.4.5.
- The first CI run after adding npm audit correctly failed and exposed that critical Vite advisory. The dependency pin has been upgraded; the new head still needs a fresh CI run to confirm the audit and all browser tests pass.
- A new Playwright regression test asserts two simultaneous protected requests with expired access credentials result in four calculation attempts (two 401s plus two retries) but exactly one refresh request.
- Backend PR #5 now tests that an in-progress Telegram update receives retryable HTTP 503 rather than being acknowledged as a completed duplicate. Its five-minute claim lease supports recovery after a worker crash.
- Automated checks remain distinct from live provider, browser cookie, Telegram client, visual, accessibility and production acceptance.

## Not implemented or not verified

- No Google OAuth client ID, authorized origins or backend CORS production origins were provisioned.
- No staging API/domain, final same-site cookie topology, BotFather Mini App URL or dedicated test bot was configured.
- No live Google sign-in, browser refresh-cookie round trip, Telegram Mini App sign-in, Telegram API or mobile-device acceptance was run.
- Persian result presentation uses a frontend translation catalogue keyed by stable calculator IDs and output keys. Any future backend-added warning, assumption, formula or step format not covered by the catalogue may still fall back to English; add translations and regression cases when the engine contract evolves.
- Visual QA and accessibility audit remain outstanding.
- Browser refresh requires a same-site deployment topology and matching backend CORS allowlist. The default `*.github.io` plus a separately hosted API topology is not supported for this cookie-refresh design; use a same-site custom domain and test it before launch.
- No frontend deployment or GitHub Pages publication has been performed.
- Mini App refresh tokens are memory-only; after a page reload the user signs in again.
- Account deletion UI is intentionally not exposed; future project/file deletion orchestration must be complete before enabling it.

## Phase gate

Keep PRs #7 and #8 in Draft. Do not merge or deploy without explicit approval. Complete staging provider acceptance, browser cookie/CSRF verification, Telegram client testing, accessibility and security review before production launch.
