# Phase 4 — Shared Frontend and Telegram Mini App

Status: implementation slice and mocked browser automation are implemented on stacked Draft PRs #7 and #8. The Paint contract test exposed an ambiguous Playwright locator, which was corrected; the corrected run passed the complete frontend E2E job. Persian calculation-result presentation has now been implemented and is awaiting CI on the latest head. This is code-verified, not provider-accepted or production-ready.

## Implemented

- React + TypeScript + Vite application under `frontend/`.
- Shared responsive workspace shell for independent browser and Telegram Mini App environments.
- Google Identity Services login flow using a backend-issued one-time nonce.
- Browser refresh uses the backend HttpOnly refresh cookie and CSRF header; a dedicated CSRF bootstrap endpoint supports the allowed same-site frontend origin. Access tokens remain memory-only.
- Active browser and Mini App sessions rotate refresh tokens automatically after an API 401 response.
- Telegram Mini App login sends Google ID token and raw Telegram initData together; Mini App refresh token remains memory-only.
- Shared account profile, language preference update, session inventory and per-session/all-session revocation.
- UI forms and result rendering for all 13 Phase 3 calculation tools.
- Persian/English navigation, calculator names/descriptions/field labels, RTL/LTR direction and document language metadata.
- Persian result presentation for all 13 calculator tool identifiers: output labels, formula descriptions, known step prefixes, current engine warnings/assumptions and the preliminary disclaimer. The calculation engine remains locale-neutral.
- Telegram safe-area viewport support, keyboard focus indicators and reduced-motion styling.
- Playwright browser E2E suite: unauthenticated access gate, mocked nonce-based browser login, authenticated rectangle calculation, Persian RTL shell, and paint-calculator request contract.
- Frontend CI typecheck/build and Playwright Chromium E2E job. The Playwright job is pinned to Ubuntu 24.04 because Playwright 1.56.1 does not support the Ubuntu 26.04 runner image used by the then-current `ubuntu-latest`.
- Static build output can be deployed independently; backend and data services remain separate.

## Verification

- PR #7 head `ef8a958e6d592034fee1d80cbb7a6d78cc130d50`: CI run 50827294207 and dependency audit 50827294117 passed.
- PR #8 head `d01160d7227331e63f28a8f27632717f713a1abd`: CI run 50828040795 and dependency audit 50828040796 passed. Frontend typecheck, Vite build, Chromium install, Playwright E2E, Ruff, mypy, Alembic upgrade, pytest and Docker build all passed.
- Paint contract follow-up commit `d79ca1b14c9c93d0c12fed89b6d41ae0e79cd6a2`: frontend typecheck, production build and all three Playwright tests passed; backend and dependency audit were still running at last check.
- Latest localization commit `ecf475c60a68de69d9bf4085882bd9d78b56cb90` is awaiting its own CI and dependency audit.
- Parent PRs #3–#6 had successful CI and dependency-audit runs on the previously inspected heads; recheck all heads before any phase-gate decision.
- The Paint form contract is now aligned with the backend engine: `wall_area`, `ceiling_area`, `opening_deductions` and `coverage_m2_per_litre`. A Playwright request-contract test asserts these keys and checks the resulting value.

These results establish automated code checks and mocked browser workflows only. They do not establish live provider, browser cookie, Telegram client, visual, accessibility or production acceptance.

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
