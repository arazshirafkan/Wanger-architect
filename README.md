# Wanger Architect

Wanger Architect is a bilingual Persian/English architecture workspace for an independent browser application, Telegram Mini App and Telegram Bot. Browser access does not require Telegram. The channels are designed to share one backend, central Wanger account, authorization model and user data.

## Current repository status

The integrated product implementation and Phase J public beta-preview scope are present on `main`. The bilingual static preview is publicly deployed, and the isolated Render staging API is now deployed and reported Live. Render application logs show repeated HTTP 200 responses from `/api/v1/ready`; this endpoint checks the configured database and Redis dependencies.

**The authenticated application is not production-ready or generally available.** The staging database is a temporary Free PostgreSQL instance expiring 22 January 2027, the Free Key Value cache has persistence disabled, and the API has not yet passed independent external endpoint verification. Real Google OAuth and Telegram credentials/provider acceptance, durable object storage, external encrypted backup/restore, live monitoring/alerts, real-host load/security testing and manual browser/device acceptance remain open. The public preview is static-only.

See `docs/PHASE_I_PROGRESS.md`, `docs/PHASE_I_ACCEPTANCE.md`, `docs/DEPLOYMENT.md` and `docs/RELEASE_CHECKLIST.md` for the current evidence and release gates.

## Product access and identity

- Independent browser application: does not require Telegram.
- Telegram Mini App and Telegram Bot: linked channels for the same Wanger account.
- Google OpenID Connect: required before protected functionality.
- Telegram identity: linked to the central account and verified server-side; it is not a separate account.
- Forced Telegram channel joining is prohibited.

The real Google OAuth and Telegram client acceptance steps are documented in `docs/PROVIDER_ACCEPTANCE_RUNBOOK.md`.

## Candidate capabilities

The current `main` branch contains implementation for:

- A modular FastAPI/Python backend with PostgreSQL, SQLAlchemy, Alembic and Redis.
- Google identity, Telegram linking, refresh/device sessions and account lifecycle.
- Deterministic architectural calculations and unit handling.
- A shared React + TypeScript + Vite frontend for browser and Telegram Mini App.
- Optional provider-independent AI gateway, explicit consent, usage reservations, private conversations and deletion.
- Owner-scoped project management, one-level subprojects, scheduled tasks, notes, progress reports, activity timeline, management dashboard, project documents and archive/restore.
- Private PDF/image previews, text extraction, local OCR (Tesseract), owner-scoped full-text search, heuristic drawing-text review, document version history/restore, quota enforcement and retryable object deletion.
- Account subscriptions with Free, Student, Professional and Studio tiers, server-enforced AI entitlements, and a non-production-only billing sandbox.
- CI, dependency audit, CodeQL security analysis, Docker staging simulation, encrypted PostgreSQL backup/restore checks, synthetic monitoring and bounded staging load-test tooling.

Repository integration is complete. Phase I adds operational tooling and repeatable simulations; live provider staging and operational acceptance remain open. Drawing review is text/OCR heuristic only; it does not parse CAD geometry or validate dimensions. DWG, DXF, IFC, Revit, CAD/BIM and 3D support are not implemented.

## AI safety and operations

AI is disabled by default. Keep `AI_ENABLED=false` until a provider is deliberately selected, its current pricing/tokenizer assumptions are verified, and an explicit budget is approved. Every external-processing request requires explicit consent; saving conversation history requires separate consent.

Scheduled expired-conversation cleanup is implemented behind a dedicated `AI_MAINTENANCE_TOKEN`, but no scheduler or secret is provisioned by this repository. Follow `docs/AI_OPERATIONS.md` before configuring one. Never commit credentials or put them in `VITE_*` variables.

## Development

### Backend

- Python 3.12+
- Install: `uv sync --dev`
- Run API: `uv run uvicorn wanger_architect.main:app --app-dir src --reload`
- Lint: `uv run ruff check .`
- Type check: `uv run mypy src`
- Tests: `uv run pytest`
- Run Telegram bot locally: `uv run wanger-bot`
- Migrations: `uv run alembic upgrade head`

### Frontend

- Node.js 22+
- `cd frontend`
- Copy `.env.example` to `.env.local`
- Configure the public Google OAuth Web client ID and API base URL.
- `npm ci`
- `npm run typecheck`
- `npm run build`
- `npm run test:proxy`
- `npm run test:e2e`

All `VITE_*` variables are public. Never put OAuth client secrets, Telegram bot tokens, database URLs, storage credentials or server API keys in the frontend.

## Public preview and feedback

- Public preview (English/Persian): https://wanger-architect-public-preview.onrender.com/
- The public landing page is live; the authenticated application is not yet generally available.

- Bilingual public preview source: `frontend/public/launch/` (English and Persian landing/privacy pages).
- Phase J status and release gates: `docs/PHASE_J_PROGRESS.md`, `docs/PHASE_J_ACCEPTANCE.md`.
- First-user feedback and triage: `docs/PHASE_J_USER_FEEDBACK.md`.
- Public bug reports and feature requests use GitHub issue forms. Never submit credentials, personal information or confidential project files in public issues.
- Optional analytics is off by default and opt-in only. It stores allowlisted daily aggregate page-category counts in Redis, without user-level event records. Administrators can inspect the aggregate summary through `GET /api/v1/admin/telemetry/summary`.

## Documentation

- `docs/PRODUCT_BRIEF.md` — original Engineering Brief and approved amendments
- `docs/PHASE_A_INTEGRATION_REPORT.md` — Phase A integration record and remaining gates
- `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`
- `docs/SECURITY.md`, `docs/THREAT_MODEL.md`, `docs/DELETION_POLICY.md`
- `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/DEPLOYMENT.md`
- `docs/PHASE_H_PROGRESS.md`, `docs/PHASE_H_ACCEPTANCE.md`
- `docs/PHASE_I_PROGRESS.md`, `docs/PHASE_I_ACCEPTANCE.md`, `docs/INFRASTRUCTURE_OPERATIONS.md`
- `docs/AI_OPERATIONS.md`, `docs/PROVIDER_ACCEPTANCE_RUNBOOK.md`
- `docs/PHASE_J_PROGRESS.md`, `docs/PHASE_J_ACCEPTANCE.md`, `docs/PHASE_J_USER_FEEDBACK.md`
- `CHANGELOG.md`, `docs/RELEASE_CHECKLIST.md`
- `frontend/README.md`

## Security and release principles

- Enforce ownership and authorization in the backend.
- Keep secrets out of Git and frontend bundles.
- Use isolated staging for provider-backed tests.
- Do not claim a test passed unless it actually ran.
- Do not treat mocked CI as live provider acceptance or security certification.
- No production deployment, paid resource, production credential change or public AI enablement without separate explicit approval.

## License

No license selected; all rights reserved by default.


## User guide

See [the Wanger Architect user guide](docs/USER_GUIDE.md) for dashboard, projects, calculations, document workflows, AI usage, account security and accessibility guidance.
