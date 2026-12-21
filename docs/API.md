# API Design

Status: contract principles and planned endpoints only; no routes are implemented.

API prefix /api/v1. OpenAPI docs. Stable error envelope: {"error":{"code":"...","message":"...","request_id":"..."}}. Pydantic validation at boundaries. Every private resource operation checks owner in service layer and returns 404 for non-owned resources. Telegram and browser sessions receive equivalent authorization under one account model.

Phase 2 authentication: secure Google OIDC flow; backend validates identity and resolves account by verified sub; session create/refresh/revoke/logout; Telegram initData validation bound to Google-authenticated account; Telegram link/unlink requires proof of both identities and audit. No Telegram-only registration or anonymous protected access. Endpoint names and cookie/token details are implementation decisions to document before coding, not invented API promises.

Phase 1 health: GET /health for process health; GET /ready for PostgreSQL/Redis readiness.
Phase 3 calculations: only approved tools; pure engine; normalized inputs, formulas, steps, assumptions and warnings.
Phase 6 AI: all calls through gateway, quotas/global budget; explicit intent before private project/file data is sent.
Phases 7-8 projects/documents: owner checks on every operation; bounded uploads or short-lived presigned URLs; authorized downloads; recoverable deletion.
Security: rate limits, generic errors, request IDs, redacted logs, configured CORS and CSRF/session controls.
