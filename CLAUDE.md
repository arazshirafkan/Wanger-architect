# Wanger Architect — Agent Instructions

## Source of truth
- Read docs/PRODUCT_BRIEF.md before work; it is the sole authority for approved scope and engineering requirements.
- Older prompts and generated plans never override it. Scope expansion requires explicit user approval.
- Distinguish approved, later-phase and out-of-scope capabilities.

## Product and access
- One bilingual product: Telegram Bot, Telegram Mini App and independent browser Web Application.
- No forced channel join, admin approval or Telegram-only account.
- Google OIDC is mandatory before protected functionality in every channel.
- Verified Google sub is the stable external identity; email is mutable profile data, never an identity key.
- One central Wanger account and shared backend/database/domain logic/authorization.
- Telegram is a linked identity; validate initData server-side in addition to Google authentication.
- Linking requires proof of control over both identities. Never auto-merge by email.

## Working method
- Inspect repository, branch, working tree and docs before changes.
- Prefer simple explicit code; record non-obvious reversible technical decisions in docs/DECISIONS.md.
- Ask before product/legal/pricing decisions, irreversible actions, paid services or production operations.
- Never commit secrets or user data.
- No force-push, history rewrite or unmerged branch deletion without approval.
- Follow phase scope/acceptance criteria. Separate automated/manual verification and report unverified criteria, limitations and blockers.
- Do not advance without approval. Passing tests/builds does not establish production readiness.

## Engineering guardrails
- Modular monolith; shared services; no duplicate business logic.
- Domain logic independent from transport, persistence and UI.
- Backend enforces authentication, authorization, ownership, validation and rate limits.
- Store only hashes of opaque session tokens; never log tokens or provider credentials.
- Google sub is the identity key; do not merge on email.
- Telegram initData must be signature- and freshness-validated server-side.
- Audit events are append-only through normal app operations; minimize PII.
- GitHub is source/CI; GitHub Pages is static-only, never backend/DB/Redis/secret host.
- File deletion is retryable/idempotent/recoverable; preserve tracking metadata until object deletion is confirmed.
- Never claim tests, security checks, manual checks or deployments passed unless actually performed.
- Production deploys, production migrations, webhook changes and paid resources require explicit approval.

## Repository layout
See docs/PRODUCT_BRIEF.md. Create folders only when they contain working code.

## Commands
- Install: uv sync --dev
- Run API: uv run uvicorn wanger_architect.main:app --app-dir src --reload
- Run Telegram bot locally (polling): uv run wanger-bot
- Lint: uv run ruff check .
- Type check: uv run mypy src
- Tests: uv run pytest
- Migrations: uv run alembic upgrade head

## Current status
Phase 0 and Phase 1 are merged into main. Phase 2 central authentication work is in progress on feat/phase-2-central-auth. Do not treat it as accepted or production-ready until its automated and manual acceptance criteria are verified and the user approves the phase gate.

Read docs/PRODUCT_BRIEF.md for the full specification.
