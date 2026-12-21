# Wanger Architect — Agent Instructions

## Source of truth
- Read docs/PRODUCT_BRIEF.md before work; it is the sole authority for approved scope and engineering requirements.
- Older prompts and generated plans never override it. Scope expansion requires explicit user approval.
- Distinguish approved, later-phase and out-of-scope capabilities.

## Product and access
- One bilingual product: Telegram Bot, Telegram Mini App and independent browser Web Application.
- No forced channel join, admin approval or Telegram-only account.
- Google OIDC is mandatory before protected functionality in every channel.
- Verified Google sub is stable external identity; email alone is never an identity key.
- One central Wanger account and shared backend/database/domain logic/authorization.
- Telegram is linked identity; validate initData server-side in addition to Google authentication.
- Linking requires proof of control over both identities. Never auto-merge by email.

## Working method
- Inspect repository, branch, working tree and docs before changes.
- Prefer simple explicit code; record non-obvious reversible technical decisions in docs/DECISIONS.md.
- Ask before product/legal/pricing decisions, irreversible actions, paid services or production operations.
- Never commit secrets or user data.
- No force-push, history rewrite or unmerged branch deletion without approval.
- Follow phase scope/acceptance criteria. Separate automated/manual verification and report unverified criteria, limitations and blockers.
- Do not advance without approval. The Phase 0→1 exception does not override a more recent explicit instruction to stop for review.

## Engineering guardrails
- Modular monolith; shared services; no duplicate business logic.
- Domain/calculation logic independent of transport, persistence and UI.
- Backend enforces authentication, authorization, ownership, validation and rate limits.
- GitHub is source/CI; GitHub Pages is static-only, never backend/DB/Redis/secret host.
- File deletion is retryable/idempotent/recoverable; preserve tracking metadata until object deletion is confirmed.
- Audit is append-only through normal operations; minimize PII and document deletion/anonymization/retention.
- Never claim tests, security checks, manual checks or deployments passed unless actually performed.
- Passing tests/builds do not establish production readiness.

## Repository layout
See docs/PRODUCT_BRIEF.md. Create folders only when they contain working code.

## Commands
No application commands exist yet. Once Phase 1 creates the backend, add exact setup/run/test/lint/type-check/Docker commands here and in README. Do not invent commands before toolchain exists.

## Git
- main is source of truth; deployments only from main.
- Use short-lived focused branches and Conventional Commits.
- Documentation amendment PRs remain open for user review.
- Production deploys, production webhook changes and migrations require explicit approval.

## Current status
Phase 0 documentation and repository inspection are complete on the documentation branch. The original Engineering Brief is preserved in docs/PRODUCT_BRIEF.md, followed by approved amendments. PR #1 is open and draft for user review. No application implementation or Phase 1 work has started.

Read docs/PRODUCT_BRIEF.md for the full specification.
