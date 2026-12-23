# Phase H — Subscription and Revenue Progress

**Status: subscription foundation, plan management UI, account-level plan persistence and sandbox lifecycle implemented on `feat/phase-h-subscriptions-billing`. Real international billing is intentionally not enabled.**

## Delivered

- Four server-defined tiers: Free, Student, Professional and Studio.
- Account-owned subscription state stored in PostgreSQL with one current subscription record per Wanger account.
- Authenticated API:
  - `GET /api/v1/subscription/plans`
  - `GET /api/v1/subscription/me`
  - `POST /api/v1/subscription/checkout`
  - `POST /api/v1/subscription/cancel`
- Subscription UI in Persian and English, responsive plan cards, current-plan state, period end and cancel-at-period-end management.
- Existing AI daily/monthly request, token, spend, image-size and output-token entitlements now resolve from the active account subscription. Trusted server-side per-user plan overrides retain priority.
- Sandbox-only subscription activation is gated by both `BILLING_SIMULATION_ENABLED=true` and a non-production `APP_ENV` value (`test` or `development`). The API returns an explicit no-charge notice.
- Expired sandbox subscriptions resolve back to Free. Cancellation retains access through the recorded period end.
- Append-only audit events for sandbox activation and cancellation scheduling.
- Alembic migration `0015_subscriptions` and tests for tier catalog, expiry, cancellation timing, sandbox checkout, production fail-closed behavior and administrative overrides.

## Revenue and payment boundary

No price or currency was supplied or approved, so plan prices remain unset rather than fabricated. No Stripe/PayPal/merchant account, tax configuration, payment method storage, invoice system, webhook signature verification, refunds or real charge flow has been added. Production checkout fails closed with HTTP 503. Sandbox activation is not a paid subscription and must never be treated as revenue.

Before enabling international payment, choose a supported provider and legal merchant jurisdiction, approve prices/currency/tax and refund terms, configure secrets in the backend secret manager, implement signed/idempotent webhooks and reconciliation, and complete provider acceptance in isolated staging. Never enable the sandbox flag in production.

## Scope note

The subscription entitlements currently govern the AI usage dimensions already defined in Phase D. Project counts, document storage bytes and team seats do not yet have approved plan limits and are not represented as enforced tier quotas. The plan catalog intentionally does not invent those limits.

## Acceptance

Automated tests and CI are required before merge. Live payment-provider acceptance is blocked by the absence of an approved merchant/provider setup and is not simulated as a successful real transaction.
