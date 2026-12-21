# Phase 0 — Repository Inspection and Amendment Report

Repository: ar azshirafkan/wanger-architect
Date: 2026-12-21
Branch: docs/phase-0-foundation

## Observed repository state
- Dedicated Wanger Architect repository; no unrelated Wanger bot/product code.
- Public visibility; default branch main.
- Main initially contained README.md, .gitignore and CLAUDE.md only; no application source, tests, dependencies, migrations, CI workflows or deployment code.
- Phase 0 branch contains initial documentation work; PR #1 is open and draft against main.
- Prior inspection found no main branch protection/rulesets; GitHub Pages disabled; no license selected.
- No secrets or production configuration found in the initial tree. Repository remains public, so do not commit secrets or proprietary production data.

## Reconciled approved decisions
1. Independent browser Web Application is current scope, not future scope.
2. Google OIDC is mandatory before protected functionality in Telegram Bot, Mini App and browser.
3. Telegram identity is linked to one Google-authenticated central Wanger account; initData remains validated but is not sufficient alone.
4. Forced Telegram channel joining is prohibited.
5. One shared frontend where practical, shared backend/database/domain/authorization/account.
6. File deletion is idempotent/retryable/recoverable; metadata remains until object deletion confirmed.
7. Audit integrity and account deletion are designed together, with delete/anonymize/retain classifications and no silent PII retention.
8. Phase reports distinguish automated/manual verification and unverified criteria. This documentation task stops for user review and does not start Phase 1.

## Phase allocation
Phase 2: Google OIDC, central accounts, Telegram linking and bot core.
Phase 4: shared browser/Telegram frontend and environment adapters.
Phase 5: hosting assessment, privacy/legal drafts, account deletion, backups and release controls.
Phase 8: reliable document deletion and recovery.
Phase 9: hardening and retention verification.

## Risks and required inputs
Google OAuth client, authorized domains and redirect URIs are required before auth integration. Production host/region/domain, R2 bucket/provider and budget need approval. Privacy/retention terms need jurisdictional review. GitHub Pages production eligibility has not been checked. Environment-specific bot tokens and AI key will be needed later and must never be committed. Manual Google and Telegram client checks require maintainer participation.

## Verification limits
Remote GitHub documentation inspection/update only. No local checkout, application build, test suite, dependency installation, CI run, deployment, live Telegram check, Google OIDC verification or storage deletion test was performed. No application code exists to test.

## Phase 0 status
Repository inspection and documentation reconciliation are prepared for user review. Phase 1 has not started, in accordance with the explicit instruction to stop before implementation.
