# Phase D — AI Architect implementation progress

**Candidate:** feat/phase-d-ai-architect  
**Pull request:** #33  
**Status:** implementation and automated acceptance complete; merged to main via PR #33. Real provider acceptance remains open.

## Implemented in this candidate

### Provider and model configuration
- Server-side provider selection through AI_PROVIDER, supporting OpenAI-compatible endpoints for OpenAI-compatible, OpenRouter, Groq, DeepSeek, Together, and Fireworks configurations.
- One provider endpoint/key is active at a time. This is not a simultaneous multi-provider profile router.
- Server-published model allowlist via AI_MODEL and AI_MODEL_ALLOWLIST; the client cannot supply arbitrary model IDs, URLs, or keys.
- Vision capability allowlist via AI_VISION_MODELS.
- Per-model input/output token pricing via AI_MODEL_PRICING_JSON, falling back to the configured default prices.
- Provider ID, model ID, price snapshot, token reservation, actual tokens, and actual cost are stored on usage reservations.

### Bilingual conversations
- Text assistant system instructions support Persian and English and follow the latest user message language.
- Conversation create/send endpoints accept a model selection from the server allowlist.
- Existing separate external-processing and history-storage consents, bounded context, owner isolation, retention, delete operations, and disclaimer remain in place.
- Browser/Mini App UI includes a configured model selector and provider identity.

### Plans and cost control
- Free, Student, Professional, and Studio tiers are defined in versioned source.
- Unlisted users default to Free. Higher tiers are assigned only through trusted AI_PLAN_OVERRIDES_JSON keyed by verified user UUID; clients cannot upgrade themselves.
- Per-minute request rate limiting plus per-day and monthly request, token, and spend ceilings.
- Shared monthly spend ceiling remains enforced across accounts.
- Reservations use conservative token estimates before provider invocation; unknown provider outcomes stay reserved pending independent reconciliation.
- Usage API and UI display current daily/monthly request, token, and spend consumption.
- No checkout, billing integration, or paid infrastructure was added.


### Initial plan matrix

| Plan | Requests/min | Requests/day | Requests/month | Tokens/day | Tokens/month | Spend/day | Spend/month | Image max | Output max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Free | 5 | 5 | 30 | 10,000 | 50,000 | $0.05 | $0.25 | 4 MiB | 512 |
| Student | 10 | 20 | 150 | 50,000 | 250,000 | $0.50 | $2.00 | 8 MiB | 1,024 |
| Professional | 20 | 100 | 1,000 | 500,000 | 2,000,000 | $5.00 | $20.00 | 12 MiB | 2,048 |
| Studio | 30 | 300 | 5,000 | 2,000,000 | 10,000,000 | $25.00 | $100.00 | 16 MiB | 4,096 |

The configured global ceilings can only lower these per-plan limits. The shared monthly budget can also stop all accounts before their individual limits are reached.

### Image analysis
- JPEG, PNG, and WebP only; SVG, animated images, PDFs, CAD/BIM files, and malformed content are rejected.
- Byte limit follows the current plan; pixel limit is 25 MP.
- Images are decoded and re-encoded as JPEG, resized to at most 2048×2048, and source metadata is stripped.
- Image processing requires a separate explicit external-processing consent.
- Only server-configured vision models are accepted. Images are not stored in conversations or database.
- Provider output clearly distinguishes visible observations from assumptions and must not infer hidden dimensions, structural capacity, material composition, or code compliance.

### Design workflows
- Structured Design Brief endpoint returns project intent, users, spaces, area schedule, site/context, relationships, aesthetic direction, constraints, assumptions, open questions, risks, usage, and disclaimer.
- Design Brief browser UI permits editing the generated JSON and copying it.
- Design decision endpoint validates unique options and criteria, normalizes criterion weights to 100 (or equal weights if none supplied), checks that every supplied option and criterion is represented, and validates scores in the 0–100 range.
- Decision output includes evidence, trade-offs, unknowns, sensitivity notes, recommendation, caveats, usage, and disclaimer.
- Both structured workflows support Persian and English and require external-processing consent.

## Fake-environment coverage added

- httpx.MockTransport fake text and vision providers verify selected model, image data URI, authorization header, response parsing, and token usage without making external network calls.
- Unit tests cover model allowlists, vision allowlists, plan overrides, invalid configuration, model-specific pricing, normalized weights, and image metadata stripping/rejection.
- PostgreSQL tests cover per-day/monthly quotas and provider/model/token reservation snapshots.
- Migration 0012_ai_plan_limits follows Phase C migration 0011_calculation_history and adds provider/model/token reservation snapshots plus a non-negative token constraint.

## Automated acceptance — PASSED

Verified implementation PR head: 5d19821b057fb5ccadf31fbe8e293a71de988cd0

Merge commit: dcb1c8355a36a8073d213dd28de70db22323de50

- Backend: **203 passed, 3 warnings**.
- Browser Playwright E2E: **14 passed**.
- Ruff: passed.
- mypy: passed.
- Alembic upgrade from empty database to head: passed; the single migration head is 0012_ai_plan_limits after 0011_calculation_history.
- Docker image build: passed.
- Container migration-head smoke test: passed.
- Frontend TypeScript type-check and production build: passed.
- Frontend security-header and Cloudflare Pages API proxy checks: passed.
- Frontend dependency audit: passed.
- Backend dependency audit: passed with the single documented CVE-2026-137940 exception described below.

CI: https://github.com/arazshirafkan/wanger-architect/actions/runs/51350490249
Dependency audit: https://github.com/arazshirafkan/wanger-architect/actions/runs/51350490265

The three backend warnings are framework/deprecation warnings; they did not fail the suite.

## Explicitly not accepted yet

- No real provider credential has been configured or used.
- No real provider billing/tokenizer invoice has been checked against the configured model prices.
- AI remains disabled by default; AI_ENABLED=true must not be set until pricing and budgets are independently verified.
- No staging deployment or live image upload has been tested.
- No payment or subscription system exists. Plan overrides are operator-controlled environment configuration.
- Only one OpenAI-compatible provider endpoint can be configured at once.
- No manual accessibility, browser/mobile, or Telegram Mini App acceptance has been performed.
- Design outputs are drafts, not planning/code/structural approvals.
