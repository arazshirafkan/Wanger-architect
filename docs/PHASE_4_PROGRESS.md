# Phase 4 — Shared Frontend and Telegram Mini App

Status: implementation in progress on `feat/phase-4-shared-frontend`, stacked on the Phase 3 calculation branch.

## Implemented in this slice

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

## Not implemented or not verified

- No Google OAuth client ID, authorized origins or backend CORS production origins were provisioned.
- No staging API/domain, final same-site cookie topology, BotFather Mini App URL or dedicated test bot was configured.
- No live Google sign-in, browser refresh-cookie round trip, Telegram Mini App sign-in, Telegram API or mobile-device acceptance was run.
- Calculation-engine formulas, steps, warnings and disclaimers are currently returned in English even when the surrounding UI is Persian; full result localization remains outstanding.
- Visual QA, accessibility audit and automated browser E2E tests remain outstanding.
- Browser refresh is designed for same-site deployment; cross-site deployments may require cookie policy changes and must be tested before launch.
- No frontend deployment or GitHub Pages publication has been performed.
- Mini App refresh tokens are memory-only; after a page reload the user signs in again.
- Account deletion UI is intentionally not exposed; future project/file deletion orchestration must be complete before enabling it.

## Verification

Frontend typecheck/build CI is configured; latest workflow result must be inspected before this slice can be considered code-verified. Provider-backed and production acceptance require the runbook in `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`.

## Phase gate

Keep the PR in Draft. Do not merge or deploy without explicit approval. Complete staging provider acceptance, browser cookie/CSRF verification, Telegram client testing, accessibility and security review before production launch.