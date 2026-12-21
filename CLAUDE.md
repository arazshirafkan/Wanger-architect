# Wanger Architect — Agent Instructions

## Source of truth
- Treat `docs/PRODUCT_BRIEF.md` as the sole authoritative product and engineering specification after the original approved brief and amendments have been copied there and reconciled.
- Do not use older prompts or informal suggestions to override the approved brief.
- Do not expand product scope without explicit user approval.
- Do not invent product, legal, pricing, infrastructure, or compliance decisions.
- Distinguish implemented features from planned or out-of-scope capabilities.

## Product identity and access
- Wanger Architect is one product with Telegram Bot, Telegram Mini App, and independent browser Web App access channels.
- Prefer one shared backend, domain/business-logic layer, account model, and data store.
- Google Sign-In via a validated OpenID Connect flow is mandatory before protected functionality in every channel.
- Use the verified Google `sub` as the stable external identity key; an email address alone is not an identity key.
- Every channel must resolve to one central internal Wanger Architect account.
- Telegram is a linked access identity, never a Telegram-only account or a bypass for mandatory Google authentication.
- Validate Telegram Mini App `initData` server-side in addition to requiring Google authentication.
- Never link or merge accounts based only on matching email addresses or frontend-supplied identifiers.

## Working method
- Inspect the repository, current branch, working tree, and relevant documentation before changing files.
- Follow the approved phase sequence and acceptance criteria.
- Work in a focused branch for each approved phase or change.
- Do not make destructive Git changes, rewrite history, or force-push without explicit approval.
- Stop at phase gates and provide an evidence-based report before proceeding, except where the approved brief explicitly authorizes an automatic transition.
- Do not begin Phase 1 until Phase 0's verbatim product brief and approved amendments are present and reconciled.

## Engineering principles
- Prefer a modular monolith unless the approved brief authorizes otherwise.
- Keep domain logic independent of transport, persistence, and user-interface concerns.
- Enforce authentication, authorization, ownership, validation, and rate limits on the backend.
- Never trust frontend-supplied identity or ownership claims.
- Never commit secrets, credentials, real user data, or production environment files.
- GitHub Pages is static hosting only; never treat it as a backend, database, Redis, or secret host.
- File deletion must be retryable and recoverable; do not remove the database record before successful object deletion.
- Keep audit events append-only through normal application operations while minimizing retained personal data.
- Do not claim tests, security checks, or deployments passed unless they were actually run and their results were observed.
- Keep documentation consistent with implemented behavior; distinguish planned from implemented features.

## Required reporting
For each approved phase, report:
1. Changes made.
2. Acceptance criteria verified.
3. Tests actually executed and their results.
4. Tests not run and why.
5. Security, privacy, and operational risks.
6. Decisions made and unresolved questions.
7. Files changed and the resulting commit or pull request.

Do not claim production readiness based only on a successful build or unit test suite.
