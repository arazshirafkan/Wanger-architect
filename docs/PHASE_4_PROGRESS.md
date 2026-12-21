# Phase 4 — Shared Frontend and Telegram Mini App

Status: implementation slice complete and automated CI green on the current PR head. Draft PR #7 remains open and stacked on Phase 3. This is code-verified, not provider-accepted or production-ready.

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
- Telegram safe-area viewport support, keyboard focus indicators and reduced-motion styling.
- Static build output can be deployed independently; backend and data services remain separate.
- Frontend CI typecheck/build job added.

## Verification

Current PR #7 head: `259f77d798fb4e3e0dc861fa21c7ed2b18ecc2e4`.

- CI run [50824962119](https://github.com/arazshirafkan/wanger-architect/actions/runs/50824962119): completed successfully on the current head.
  - Backend: Ruff, mypy, Alembic upgrade against PostgreSQL, pytest and Docker build all passed.
  - Frontend: dependency installation, TypeScript typecheck and Vite production build all passed.
- Dependency audit run [50824962352](https://github.com/arazshirafkan/wanger-architect/actions/runs/50824962352): completed successfully on the current head.
- Parent stack PRs #3–#6 have previously inspected successful CI and dependency-audit runs; their latest heads should be rechecked before any phase-gate decision.

These results establish automated code checks only. They do not establish live provider, browser, Telegram client, visual, accessibility or production acceptance.

## Not implemented or not verified

- No Google OAuth client ID, authorized origins or backend CORS production origins were provisioned.
- No staging API/domain, final same-site cookie topology, BotFather Mini App URL or dedicated test bot was configured.
- No live Google sign-in, browser refresh-cookie round trip, Telegram Mini App sign-in, Telegram API or mobile-device acceptance was run.
- Calculation-engine formulas, steps, warnings and disclaimers are currently returned in English even when the surrounding UI is Persian; full result localization remains outstanding.
- Visual QA, accessibility audit and automated browser E2E tests remain outstanding.
- Browser refresh requires a same-site deployment topology and matching backend CORS allowlist. The default `*.github.io` plus a separately hosted API topology is not supported for this cookie-refresh design; use a same-site custom domain and test it before launch.
- No frontend deployment or GitHub Pages publication has been performed.
- Mini App refresh tokens are memory-only; after a page reload the user signs in again.
- Account deletion UI is intentionally not exposed; future project/file deletion orchestration must be complete before enabling it.

## Phase gate

Keep PR #7 in Draft. Do not merge or deploy without explicit approval. Complete staging provider acceptance, browser cookie/CSRF verification, Telegram client testing, accessibility and security review before production launch.


## Browser automation follow-on

A separate stacked Draft PR adds Playwright browser E2E coverage without changing the feature PR's implementation history. Tests mock Google Identity Services and backend HTTP responses and cover: unauthenticated access gate, nonce-based browser login request contract, authenticated rectangle calculation flow and Persian RTL shell. CI installs Chromium and runs this suite.

A defect found during review was fixed in the follow-on branch: Telegram Mini App refresh requests now explicitly send `Content-Type: application/json` when posting the in-memory refresh token. Required JSON calculator textareas now also use native required-field validation.

These are mocked browser integration checks, not live Google OAuth, production cookie/CORS, Telegram initData or deployed-service acceptance. The follow-on PR's CI result must pass before these changes are treated as verified.
