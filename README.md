# Wanger Architect

Wanger Architect is a bilingual Persian/English architecture workspace accessible through Telegram Bot, Telegram Mini App and an independent browser Web Application. The browser app does not require Telegram. All channels share one backend, domain/business logic, authorization model, central Wanger account and data.

## Authentication

Google Sign-In using OpenID Connect is mandatory before protected functionality in every channel. The backend verifies Google ID tokens and identifies accounts by the stable Google `sub` claim, never by email. Telegram is a linked access channel, not a separate account. Telegram Mini App identity linking validates signed `initData` server-side. Forced Telegram channel joining is prohibited.

The Phase 2 authentication foundation is under development on `feat/phase-2-central-auth`. It is not yet a production-ready login system. See `docs/PHASE_2_PROGRESS.md` for implemented and outstanding work.

## Scope

Approved capabilities: architecture calculations, AI-assisted workflows when enabled, project management, secure documents/files and account preferences. Design Studio, Materials & Standards, Academy, payments, remote Hub, CAD/BIM and 3D modeling remain out of scope until separately specified and approved.

## Development

- Python 3.12+
- Install: `uv sync --dev`
- Run API: `uv run uvicorn wanger_architect.main:app --app-dir src --reload`
- Lint: `uv run ruff check .`
- Type check: `uv run mypy src`
- Tests: `uv run pytest`
- Run Telegram bot locally (polling): `uv run wanger-bot`
- Migrations: `uv run alembic upgrade head`

Copy `.env.example` to `.env` and configure local PostgreSQL/Redis. Google and Telegram credentials are required for real provider integration; never commit them. Production/staging configuration fails closed when provider credentials are absent.

## Documentation

- PRODUCT_BRIEF.md — original Engineering Brief followed by authoritative approved amendments
- PHASE_0_INSPECTION.md — repository inspection
- PHASE_2_PROGRESS.md — current authentication implementation and phase gate
- CALCULATIONS.md — calculation-engine scope, formulas, input rules and acceptance criteria
- ARCHITECTURE.md, DATABASE.md, API.md
- SECURITY.md, DEPLOYMENT.md
- ROADMAP.md, DECISIONS.md
- CLAUDE.md — agent instructions

## Principles

Modular monolith; shared backend and frontend where practical; mandatory Google auth; no forced join; backend ownership enforcement; GitHub Pages static-only; no secrets in Git; report only checks actually executed.

## Security

Never commit credentials, API keys, Google OAuth secrets, Telegram tokens, database URLs, private user data or production configuration. Use safe dummy values in `.env.example`.

## License

No license selected; all rights reserved by default.
