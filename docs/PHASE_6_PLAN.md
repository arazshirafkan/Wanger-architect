# Phase 6 — AI Gateway and AI Architect

## Scope of this implementation slice

This first slice establishes a safe, provider-independent AI boundary. It does not claim the full AI Architect product is complete.

### Included
- A provider contract independent from FastAPI and persistence.
- One OpenAI-compatible HTTP adapter configured only by server-side environment variables.
- AI disabled by default; absence of credentials produces an explicit unavailable response and never a fabricated answer.
- Authenticated API access only.
- Explicit per-request consent before user text is sent to an external provider.
- Strict input/output bounds, per-user rate limiting, timeouts, bounded response parsing and safe provider errors.
- Provider/model metadata and token usage returned by the adapter for later durable usage accounting.
- Tests use mocked HTTP transport; no paid API or external credentials required.

### Deliberately not claimed complete
- Durable conversation history and context management.
- Durable token/cost ledger, tier quotas and atomic global monthly spend budget.
- Provider-backed live acceptance.
- Frontend AI Architect conversation UI and Telegram conversational flow.
- User-facing privacy controls and retention/deletion orchestration for AI conversations.
- Image analysis, file/project context, tool calling, streaming and multi-provider failover.

These are subsequent Phase 6 work items. Do not store prompts or completions in logs or audit metadata. Do not send project/file data to a provider in this slice. Every request is standalone and requires explicit consent.

## Security and correctness decisions
1. The browser never receives provider credentials. All provider settings are server-side.
2. AI is optional. All existing non-AI routes remain usable with AI disabled.
3. No provider response is treated as architectural, structural, regulatory or engineering approval.
4. Provider errors fail closed and do not expose upstream response bodies, credentials or stack traces.
5. The gateway applies request-size, output-token and timeout bounds and per-user rate limiting.
6. Cost accounting must use actual provider-reported token usage and configured pricing. Missing usage/pricing must be marked unknown, never guessed.
7. The global monthly budget must be enforced atomically before a request is sent. This first slice does not yet claim that control; it must be implemented before enabling AI for public users.
8. Tests must not require live credentials, paid services or outbound network access.

## Acceptance gates
- Unit tests for provider-independent contracts and malformed provider responses.
- HTTP adapter tests for headers, request shape, timeout/error handling and token usage parsing.
- API tests for authentication, explicit consent, validation, disabled provider and rate-limit failures.
- Ruff, mypy, PostgreSQL migration checks, pytest, Docker build, dependency audit and frontend checks.
- Manual provider acceptance remains outstanding until a user-approved free/no-card provider is available.
