# API Design

Status: evolving API contracts. Phase 1 health endpoints and the Phase 2 authentication endpoints listed below are implemented; other endpoints remain planned.

API prefix /api/v1. OpenAPI docs. Stable error envelope: {"error":{"code":"...","message":"..."}}. Pydantic validation at boundaries. Every private resource operation checks owner in service layer and returns 404 for non-owned resources. Telegram and browser sessions receive equivalent authorization under one account model.

## Phase 1
- GET /health — process liveness.
- GET /ready — PostgreSQL/Redis readiness.

## Phase 2 authentication
- POST /auth/google — accepts a Google ID token and a channel discriminator. Browser channel does not accept Telegram proof. Telegram Mini App channel requires raw signed initData and links the verified Telegram identity in the same account transaction.
- GET /auth/me — current Wanger account; requires a valid bearer session.
- POST /auth/logout — revokes the current session.
- POST /auth/telegram/link — authenticated account plus raw Telegram initData proof.
- POST /auth/telegram/unlink — authenticated account plus raw Telegram initData proof.

Google `sub` is the stable identity key; email is mutable profile data and never triggers account merge. Sessions are opaque random bearer values; only their SHA-256 hashes are stored. Authentication endpoints use Redis-backed rate limits and fail closed if Redis is unavailable. The regular Telegram Bot login handoff is not yet implemented. Browser cookie/CSRF strategy and session refresh/rotation remain open before frontend integration.

## Later phases
Phase 3 calculations: only approved tools; pure engine; normalized inputs, formulas, steps, assumptions and warnings.
Phase 6 AI: all calls through gateway, quotas/global budget; explicit intent before private project/file data is sent.
Phases 7-8 projects/documents: owner checks on every operation; bounded uploads or short-lived presigned URLs; authorized downloads; recoverable deletion.

## Security
Generic errors, request IDs, redacted logs, configured CORS and channel-appropriate CSRF/session controls. Do not expose protected features before authentication and authorization.
