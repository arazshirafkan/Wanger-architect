# Phase 6 — Hardening Acceptance Checklist

## Code / CI
- [ ] Full stacked PR chain has been independently reviewed and merged in dependency order.
- [ ] Ruff and strict mypy pass.
- [ ] Pytest passes against PostgreSQL 16 and Redis 7.
- [ ] Alembic empty-to-head and previous-head upgrade pass.
- [ ] Docker build and runtime migration smoke test pass.
- [ ] Frontend npm audit, TypeScript, Vite build, proxy tests and Playwright pass.
- [ ] Secret scan and container image vulnerability scan are configured and reviewed.
- [ ] Authorization tests cover cross-account access for projects, tasks, files, conversations and account deletion.
- [ ] Concurrency/load tests cover refresh rotation, quota reservation, webhook deduplication and deletion workers.

## Operational evidence
- [ ] Isolated staging is deployed from reviewed main with no paid resource.
- [ ] Real Google and Telegram provider acceptance passes.
- [ ] S3-compatible upload/download/delete and versioning behavior are verified.
- [ ] Scheduled file and AI retention cleanup runs repeatedly.
- [ ] Retry exhaustion triggers an alert and operator recovery is tested.
- [ ] PostgreSQL backup is restored into an isolated database and application smoke checks pass.
- [ ] Monitoring alert reaches the intended operator.
- [ ] Migration rollback/recovery plan is tested on disposable staging data.
- [ ] Incident response and rollback runbooks identify owners and first actions.

## Human review
- [ ] Independent security review / penetration test.
- [ ] Accessibility review on desktop, mobile and Telegram clients.
- [ ] Persian RTL and English LTR visual review.
- [ ] Privacy policy, terms, retention and account-deletion language reviewed for target jurisdictions.
- [ ] Engineering calculation disclaimers and AI safety disclaimers reviewed.

## Release gate
No production deployment, production webhook change, paid resource, or public AI enablement is authorized by this checklist. Each requires a separate explicit approval.
