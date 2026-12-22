# Wanger Architect

Wanger Architect is a bilingual Persian/English architecture workspace accessible through an independent browser application, Telegram Mini App and Telegram Bot. Browser access does not require Telegram. Supported channels share one backend, central Wanger account, authorization model and data.

## Authentication

Google Sign-In using OpenID Connect is mandatory before protected functionality in every channel. The backend verifies Google ID tokens and identifies accounts by the stable Google `sub` claim, never by email. Telegram is a linked access channel, not a separate account. Telegram Mini App login proves both Google identity and Telegram control through server-validated initData. Forced Telegram channel joining is prohibited.

The central auth stack is under development across Draft PRs #3–#5. It is not production-ready until provider-backed staging and security acceptance are complete.

## Optional AI gateway

The provider-independent AI gateway and initial cost controls are under development on Draft PR #15. AI is disabled by default. Every request requires explicit consent, and a durable PostgreSQL reservation checks the shared monthly budget and per-user monthly request quota before any provider call. Unknown provider outcomes keep their reservation charged until an active administrator independently verifies provider usage and submits token counts through the audited reconciliation endpoint. The endpoint does not verify provider billing itself. The stateless completion endpoint does not persist prompts or answers; the separate saved-conversation endpoints persist content only after explicit history-storage consent. No project/file context is attached. Do not enable public AI until provider pricing/tokenizer assumptions, operator procedures, privacy/deletion and live provider acceptance are reviewed.

See `docs/PHASE_6_PLAN.md` and the `AI_*` settings in `.env.example`. Never expose AI credentials through `VITE_*` variables.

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
- `docs/ROADMAP.md`, `docs/DECISIONS.md`
- `frontend/README.md`

## Principles

Modular monolith; shared backend and frontend; mandatory Google auth; no forced join; backend ownership enforcement; GitHub Pages is static-only; no secrets in Git; report only checks actually executed. No production deployment or merge occurs without explicit approval.

## License

No license selected; all rights reserved by default.


### AI conversation privacy

Draft PR #16 adds an optional saved-conversation workflow to the shared browser and Telegram Mini App. External processing and history storage require separate explicit consent. The stateless completion endpoint remains non-persistent. Users can delete one conversation or all history; account deletion purges AI message content. Default saved-history expiry is 30 days after the latest turn. A recurring physical-cleanup job is still required before public launch. The Telegram `/architect` command opens the shared Mini App; native AI replies inside Telegram chat are not yet implemented.


## Documents and file lifecycle (Draft PR #25)

The document module supports PDF, JPEG, PNG and WebP files up to 20 MiB each, with a 200 MiB per-account quota. Active, queued-for-deletion and deletion-failed files continue consuming quota until object deletion succeeds; only completed deletions release it. Files are stored through a local-development or S3-compatible adapter; database rows contain metadata and random object keys, not file bytes. File deletion is asynchronous: the API queues a durable deletion record and an authenticated maintenance endpoint performs bounded retries. See DATABASE.md, SECURITY.md and PHASE_5_DOCUMENT_MANAGEMENT_PROGRESS.md. Configure FILE_MAINTENANCE_SECRET in the backend secret manager for staging/production. Do not claim scheduled cleanup until a scheduler invokes the endpoint and alerting is verified.
