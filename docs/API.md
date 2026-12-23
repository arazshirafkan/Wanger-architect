# API Design

Status: evolving API contracts. Phase 1 health, Phase 2 authentication/webhook, Phase 3 calculations and the initial Phase 6 AI completion endpoint are implemented on open Draft PR branches; they are not merged or production-accepted.

API prefix /api/v1 for application APIs. Telegram webhook is intentionally mounted at /telegram/webhook. OpenAPI docs. Stable error envelope: {"error":{"code":"...","message":"..."}}. Pydantic validation at boundaries. Every private resource operation checks owner in service layer and returns 404 for non-owned resources. Telegram and browser sessions receive equivalent authorization under one account model.

## Phase 1
- GET /api/v1/health — process liveness.
- GET /api/v1/ready — PostgreSQL/Redis readiness.

## Phase 2 authentication
- POST /api/v1/auth/google/challenge — issues a short-lived, one-time OIDC nonce; pass it to Google Identity Services.
- POST /api/v1/auth/google — accepts a Google ID token, the issued nonce and a channel discriminator. The nonce claim is verified and consumed once. Browser channel does not accept Telegram proof. Telegram Mini App channel requires raw signed initData and links the verified Telegram identity in the same account transaction.
- GET /api/v1/auth/me — current Wanger account; requires a valid bearer session.
- PATCH /api/v1/auth/preferences — updates the authenticated account language (English or Persian).
- GET /api/v1/auth/csrf — returns the readable CSRF double-submit proof from the browser cookie to an allowed same-site frontend origin.
- POST /api/v1/auth/refresh — browser channel uses an HttpOnly refresh cookie plus matching X-CSRF-Token double-submit proof; Telegram Mini App channel supplies its refresh token in the request body. Rotates the single-use token and issues a new 15-minute access session. Reuse revokes the entire family.
- GET /api/v1/auth/sessions — list the authenticated account's device/session families with channel, creation, last-use, expiry and revocation timestamps.
- DELETE /api/v1/auth/sessions — revoke every device/session family for the authenticated account.
- DELETE /api/v1/auth/sessions/{family_id} — revoke one of the authenticated account's device/session families; another account's family is indistinguishable from missing.
- POST /api/v1/auth/logout — revoke only the current access session's device family.
- POST /api/v1/auth/delete-account — requires an authenticated session and exact `DELETE MY ACCOUNT` confirmation; anonymizes the profile, removes external identity links and revokes credentials.
- POST /api/v1/auth/telegram/link — authenticated account plus raw Telegram initData proof.
- POST /api/v1/auth/telegram/unlink — authenticated account plus raw Telegram initData proof.
- POST /telegram/webhook — Telegram Bot API webhook; validates the configured secret-token header and uses Redis update claims to deduplicate delivery without losing retryable failures.

Google sub is the stable identity key; email is mutable profile data and never triggers account merge. Access sessions are opaque random bearer values with a 15-minute default lifetime; refresh tokens have a 30-day default lifetime. Both are stored only as SHA-256 hashes. Refresh rotation is single-use; reuse revokes the token family. Browser refresh tokens are HttpOnly cookies (Secure in staging/production, SameSite=Lax); a separate SameSite=Strict readable CSRF cookie must match the X-CSRF-Token header. CORS explicitly allows credentials and that header. Authentication routes use Redis-backed rate limits and fail closed if Redis is unavailable. The regular bot's sign-in handoff opens the Mini App, where Google authentication and Telegram initData are verified together.

## Phase 2 administration
- GET /api/v1/admin/audit-events — active-admin-only, read-only audit event listing with bounded limit/offset pagination. Response omits event metadata and personal profile fields. No admin write/role-management endpoints are exposed.

## Phase 3 calculations
- POST /api/v1/calculations/{tool} — authenticated deterministic calculation endpoint. Request body: {"inputs": {...}}. Supported tools: area.rectangle, area.triangle, area.circle, area.polygon, volume.rectangular_prism, volume.cylinder, scale.converter, stair.geometry, ramp.geometry, room.planner, wall.area, flooring.quantity and paint.quantity. Results include normalized SI inputs, outputs, formulas, steps, assumptions, warnings, engine version and a preliminary-estimate disclaimer. Invalid inputs return 422; unknown tools return 404.

## Phase 6 AI gateway (initial slice on Draft PR #15)
- POST /api/v1/ai/completions — authenticated standalone prompt completion. Body: {"prompt":"...","consent_to_external_processing":true}. Explicit consent is mandatory; prompts are limited to 8,000 characters and provider output tokens are bounded by server settings. AI is disabled by default. Per-user minute rate limits fail closed if Redis is unavailable.
- Before an outbound call, the API creates a durable PostgreSQL usage reservation and checks the per-user monthly request cap and shared monthly USD budget under a transaction-scoped advisory lock. The reservation estimates up to four input tokens per Unicode character plus the full output-token allowance. After a response, valid provider token counts are reconciled to actual cost. Missing usage or ambiguous upstream failures remain charged as `unknown`; they are not silently refunded. The ledger stores only user reference, period, token counts, cost and status, never prompt or completion text.
- AI enablement requires a positive monthly budget and both explicit input/output token prices, in addition to server-side credentials/model. The cost reservation is conservative but not a tokenizer guarantee; verify it against the chosen provider before public use. Unknown reservations require an active administrator to verify provider billing and use the audited reconciliation endpoint documented below. No public enablement is approved.
- Remaining at this gateway slice: provider/tokenizer validation, documented operator verification procedure, tiered quotas, provider-backed acceptance and broader bilingual UX. Conversation and shared frontend work is tracked below. No project/file context is sent.

## Later phases
Phases 7-8 projects/documents: owner checks on every operation; bounded uploads or short-lived presigned URLs; authorized downloads; recoverable deletion.

## Security
Generic errors, request IDs, redacted logs, configured CORS and channel-appropriate CSRF/session controls. Do not expose protected features before authentication and authorization.


### Phase 6 operator usage reconciliation (admin only)

- GET /api/v1/ai/admin/usage/unknown?limit=50&offset=0 — lists unresolved `unknown` reservations. Requires an active admin; page size 1–100. The response contains reservation ID, internal user ID, period, reserved USD amount and creation time only.
- POST /api/v1/ai/admin/usage/{reservation_id}/reconcile — body: `{"input_tokens":123,"output_tokens":45}`. Requires an active admin and an existing `unknown` reservation. The token counts must be independently verified against provider billing/usage records. The endpoint applies the immutable per-million token price snapshots stored on the reservation, replaces the conservative reservation with the verified amount, and records an `ai.usage_reconciled` audit event atomically with the status update. Repeated or non-unknown reconciliation returns 409. This operation does not call the provider.


Each reservation snapshots the configured input/output token prices at request time. Reconciliation uses those stored prices, not whatever prices happen to be configured later.


### Phase 6 saved AI conversations (Draft PR #16)

Saved history is a separate feature from external-provider consent. `POST /api/v1/ai/conversations` requires both `consent_to_external_processing: true` and `save_history: true`; neither consent is inferred from the other. Each follow-up `POST /api/v1/ai/conversations/{id}/messages` requires fresh external-processing consent. Existing `POST /api/v1/ai/completions` remains stateless and does not persist prompt or answer text.

- `GET /api/v1/ai/conversations` — lists the authenticated user's unexpired conversations (up to 50) and configured retention days.
- `POST /api/v1/ai/conversations` — creates a saved conversation and its first turn.
- `GET /api/v1/ai/conversations/{id}` — returns the owner's messages only.
- `POST /api/v1/ai/conversations/{id}/messages` — adds a turn using at most 20 prior messages and 20,000 characters of context; each conversation is capped at 100 stored messages. Concurrent stale turns are rejected with HTTP 409 so a response is never generated from an outdated history snapshot.
- `DELETE /api/v1/ai/conversations/{id}` and `DELETE /api/v1/ai/conversations` — permanently delete one or all saved conversations for the authenticated user.
- `DELETE /api/v1/ai/admin/conversations/expired` — active-admin-only, audited physical cleanup of all expired conversations.

The default retention is 30 days since the latest turn (configurable with `AI_CONVERSATION_RETENTION_DAYS`, 1–365). Expired conversations are excluded from reads immediately and are physically removed when the owner next accesses the conversation list/create/read/continue endpoints, or when an active administrator runs the cleanup endpoint. A recurring scheduled cleanup job is still required before public launch. Account deletion immediately purges the user's AI conversations/messages and nulls the user reference on retained cost-ledger rows.


## Phase C — expanded calculations and private history

The authenticated calculation endpoint remains `POST /api/v1/calculations/{tool}`. The catalog now contains 17 identifiers:

- Original 13: `area.rectangle`, `area.triangle`, `area.circle`, `area.polygon`, `volume.rectangular_prism`, `volume.cylinder`, `scale.converter`, `stair.geometry`, `ramp.geometry`, `room.planner`, `wall.area`, `flooring.quantity`, `paint.quantity`.
- Phase C additions: `unit.converter`, `roof.geometry`, `concrete.quantity`, `site.metrics`.

Saved history endpoints:

- `POST /api/v1/calculations/history` — body: `{"tool":"area.rectangle","title":"Living room floor","inputs":{"width":5,"height":4},"project_id":null}`. Recomputes on the server and persists normalized inputs plus result snapshot. `title` and `project_id` are optional; a supplied project must be active and owned by the caller.
- `GET /api/v1/calculations/history?limit=20&offset=0` — owner-scoped summary list, page size 1–50; optional `project_id` filter.
- `GET /api/v1/calculations/history/{calculation_id}` — owner-scoped detail with normalized inputs and result.
- `DELETE /api/v1/calculations/history/{calculation_id}` — owner-scoped deletion, returns 204.

Save/delete operations emit minimal audit events. Inputs and result content are not written to audit metadata. History records retain their calculation snapshot if the associated project is deleted; the project reference becomes null. Account deletion cascades calculation history.

## Phase F — Document center API

- GET /files/{file_id}/preview — private inline PDF/image preview.
- GET /files/search?q=... — owner-scoped search in filenames and extracted text.
- POST /files/{file_id}/extract?run_ocr=true — extract PDF text and optionally OCR scans/images.
- GET /files/{file_id}/text — read stored extraction result.
- POST /files/{file_id}/analyze-drawing — heuristic text/OCR analysis of drawing labels, scale and dimension candidates.
- GET /files/{file_id}/versions — list versions in the logical document group.
- POST /files/{file_id}/versions — append a new immutable version.
- POST /files/{file_id}/versions/{version_id}/restore — restore by appending a new version copied from the selected version.

All routes require the existing authenticated user context and enforce file ownership. Drawing analysis is advisory and does not measure CAD geometry.


## Phase H — Subscription management

All subscription routes require the authenticated central Wanger account.

- `GET /api/v1/subscription/plans` — returns Free, Student, Professional and Studio entitlements. Prices and currency remain null until approved. `billing_status` is `not_configured` in normal operation and `sandbox_available` only when the explicit development/test sandbox flag is enabled.
- `GET /api/v1/subscription/me` — returns the current account's plan, state, provider and billing period.
- `POST /api/v1/subscription/checkout` — accepts only Student, Professional or Studio. It returns HTTP 503 in production or whenever sandbox is not explicitly enabled. In test/development with `BILLING_SIMULATION_ENABLED=true`, it creates a 30-day sandbox subscription and clearly states that no money was charged.
- `POST /api/v1/subscription/cancel` — requires `{"confirm":true}` and schedules an active paid-tier subscription to end at its current period boundary. It does not claim a provider-side cancellation.

AI quotas resolve from the unexpired active subscription. Explicit server-side user plan overrides take precedence. There is no real payment provider, checkout URL, payment method, invoice, refund, webhook, or real revenue flow.
