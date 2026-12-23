# Phase I Final Release Infrastructure Hardening Plan

> **For agentic workers:** Execute task-by-task and verify every task before integration.

**Goal:** Close the remaining Phase I source-level gaps while keeping the live staging boundary honest and safe.

**Architecture:** Preserve the modular FastAPI service, Docker image, GitHub Actions and Render staging candidate. Add a tightly scoped staging-only compatibility switch for Render's private Redis URL and disposable local file storage; keep Production strict. Add independent secret and container-image scanning, then reconcile operational documentation with the actual connected provider resources.

**Tech Stack:** Python 3.12, Pydantic Settings, pytest, GitHub Actions, Gitleaks, Trivy, Render Free.

**Spec:** `docs/PRODUCT_BRIEF.md`, `docs/DEPLOYMENT.md`, `docs/PHASE_I_ACCEPTANCE.md`.

## Global Constraints

- No paid plans, card prompts, paid trials, auto-upgrades or production deployments.
- Never commit provider credentials or real user data.
- Production continues to require HTTPS Redis and S3-compatible object storage.
- Staging-only ephemeral storage is permitted only with an explicit opt-in and must never be used for real user documents.
- The connected Render free PostgreSQL expires after 30 days; free Key Value is volatile.
- A CI simulation is not live provider acceptance.

## Review Focus

- A staging flag must not weaken Production validation.
- Plaintext Redis is allowed only for a Render internal hostname on port 6379.
- Provider-native `postgresql://` URLs must be normalized to SQLAlchemy's asyncpg driver.
- Secret scanning must inspect git history, not only the current working tree.
- Container scanning must fail on fixable HIGH/CRITICAL vulnerabilities.

---

### Task 1: Narrow staging-only infrastructure compatibility

**Files:**
- Modify: `src/wanger_architect/core/config.py`
- Modify: `tests/test_config.py`

- [ ] Add explicit staging-only opt-ins for Render private Redis and ephemeral local file storage.
- [ ] Normalize provider-native PostgreSQL URLs to `postgresql+asyncpg://`.
- [ ] Add tests for positive staging cases and negative Production/non-Render cases.
- [ ] Run config tests, Ruff and Mypy.

### Task 2: Add supply-chain security scans

**Files:**
- Modify: `.github/workflows/ci.yml`
- Create: `.github/workflows/secret-scan.yml`

- [ ] Add Gitleaks history scanning on PR, main push and weekly schedule.
- [ ] Add Trivy scan for the built Docker image, failing on fixable HIGH/CRITICAL vulnerabilities.
- [ ] Verify the actions use current Node-compatible releases and least-privilege permissions.

### Task 3: Reconcile release records with live resource state

**Files:**
- Modify: `docs/PHASE_I_PROGRESS.md`
- Modify: `docs/PHASE_I_ACCEPTANCE.md`
- Modify: `docs/INFRASTRUCTURE_OPERATIONS.md`
- Modify: `docs/DEPLOYMENT.md`
- Modify: `docs/ROADMAP.md`
- Modify: `README.md`

- [ ] Record the existing Frankfurt Render free PostgreSQL and Key Value resources, their limits, and the absence of an Architect API service.
- [ ] Keep real Google/Telegram provider, object storage, alert delivery, external backup and deployed frontend gates open until evidence exists.
- [ ] Preserve the long-term self-hosted Docker Compose/VPS target and no-paid-resource rule.
- [ ] Record the exact CI and live-provider evidence.

### Task 4: Verify and integrate

- [ ] Run the complete backend and frontend CI, dependency audit, Gitleaks, Trivy, migration round-trip, Docker, backup/restore and load simulation.
- [ ] Review the final diff for accidental secrets and unsafe Production relaxations.
- [ ] Merge only after all automated checks pass.
