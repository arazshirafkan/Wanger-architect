# Wanger Architect — Agent Instructions

## Source of truth
- Treat `docs/PRODUCT_BRIEF.md` as the authoritative product and engineering specification once added.
- Do not use older prompts or informal suggestions to override the approved brief.
- Do not expand product scope without explicit user approval.
- Do not invent product, legal, pricing, infrastructure, or compliance decisions.

## Working method
- Inspect the repository, current branch, working tree, and relevant documentation before changing files.
- Follow the approved phase sequence and acceptance criteria.
- Work in a focused branch for each approved phase or change.
- Do not make destructive Git changes, rewrite history, or force-push without explicit approval.
- Stop at phase gates and provide an evidence-based report before proceeding, except where the approved brief explicitly authorizes an automatic transition.

## Engineering principles
- Prefer a modular monolith unless the approved brief authorizes otherwise.
- Keep domain logic independent of transport, persistence, and user-interface concerns.
- Enforce authentication, authorization, ownership, validation, and rate limits on the backend.
- Never trust frontend-supplied identity or ownership claims.
- Never commit secrets, credentials, real user data, or production environment files.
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
