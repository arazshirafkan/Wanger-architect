# Wanger Architect

Wanger Architect is a bilingual Persian/English architecture workspace accessible through an independent browser application, Telegram Mini App and Telegram Bot. Browser access does not require Telegram. Supported channels share one backend, central Wanger account, authorization model and data.

## Authentication

Google Sign-In using OpenID Connect is mandatory before protected functionality in every channel. The backend verifies Google ID tokens and identifies accounts by the stable Google `sub` claim, never by email. Telegram is a linked access channel, not a separate account. Telegram Mini App login proves both Google identity and Telegram control through server-validated initData. Forced Telegram channel joining is prohibited.

The central auth stack is under development across Draft PRs #3–#5. It is not production-ready until provider-backed staging and security acceptance are complete.

## Optional AI gateway

The provider-independent AI gateway and initial cost controls are implemented across the Phase 3 work in Draft PRs #21 and #23. AI is disabled by default. Every request requires explicit consent, and a durable PostgreSQL reservation checks the shared monthly budget and per-user monthly request quota before any provider call. Unknown provider outcomes keep their reservation charged until an active administrator independently verifies provider usage and submits token counts through the audited reconciliation endpoint. The endpoint does not verify provider billing itself; reconciliation now requires a non-secret evidence reference recorded in the audit event. A dedicated secret-authenticated maintenance endpoint supports scheduled deletion of expired conversations; configure `AI_MAINTENANCE_TOKEN` only in the backend secret manager and follow `docs/AI_OPERATIONS.md`. The stateless completion endpoint does not persist prompts or answers; the separate saved-conversation endpoints persist content only after explicit history-storage consent. No project/file context is attached. Do not enable public AI until provider pricing/tokenizer assumptions, operator procedures, privacy/deletion and live provider acceptance are reviewed.

See `docs/PHASE_3_AI_ARCHITECT_PROGRESS.md`, `docs/PHASE_3_AI_ARCHITECT_ACCEPTANCE.md`, `docs/AI_OPERATIONS.md`, and the `AI_*` settings in `.env.example`. Never expose AI credentials through `VITE_*` variables.

## Frontend

The shared React + TypeScript + Vite application is in `frontend/`. It provides browser and Telegram Mini App UI, bilingual layout, account/session controls and forms for all 13 implemented calculation tools.

See `frontend/README.md` for local setup, Google OAuth configuration and token-handling constraints. Frontend build output is static; API, PostgreSQL, Redis and object storage require separate hosting.

## Backend development

- Python 3.12+
- Install: `uv sync --dev`
- Run API: `uv run uvicorn wanger_architect.main:app --app-dir src --reload`
- Lint: `uv run ruff check .`
- Type check: `uv run mypy src`
- Tests: `uv run pytest`
- Run Telegram bot locally: `uv run wanger-bot`
- Migrations: `uv run alembic upgrade head`

## Frontend development

- Node.js 22+
- `cd frontend`
- Copy `.env.example` to `.env.local`
- Configure `VITE_API_BASE_URL` and the public Google OAuth Web client ID.
- `npm install`
- `npm run dev`
- `npm run typecheck`
- `npm run build`

Never place OAuth client secrets, Telegram bot tokens, database URLs or server API keys in Vite environment variables. Every `VITE_*` value is public.

## Documentation

- `docs/PRODUCT_BRIEF.md` — original Engineering Brief and approved amendments
- `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`
- `docs/PHASE_2_PROGRESS.md`, `docs/PHASE_3_PROGRESS.md`, `docs/PHASE_4_PROGRESS.md`
- `docs/PHASE_4_ACCEPTANCE_RUNBOOK.md`
- `docs/CALCULATIONS.md`, `docs/SECURITY.md`, `docs/DEPLOYMENT.md`
- `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/AI_OPERATIONS.md`
- `frontend/README.md`

## Principles

Modular monolith; shared backend and frontend; mandatory Google auth; no forced join; backend ownership enforcement; GitHub Pages is static-only; no secrets in Git; report only checks actually executed. No production deployment or merge occurs without explicit approval.

## License

No license selected; all rights reserved by default.


### AI conversation privacy

Phase 3 PRs #21 and #23 add an optional saved-conversation workflow to the shared browser and Telegram Mini App. External processing and history storage require separate explicit consent. The stateless completion endpoint remains non-persistent. Users can delete one conversation or all history; account deletion purges AI message content. Default saved-history expiry is 30 days after the latest turn. A recurring physical-cleanup scheduler must still be configured and verified before public launch. The Telegram `/architect` command opens the shared Mini App; native AI replies inside Telegram chat are not yet implemented.
