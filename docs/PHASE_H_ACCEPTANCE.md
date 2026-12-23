# Phase H — Subscription and Revenue Acceptance

## Automated acceptance checklist

- [x] Free, Student, Professional and Studio are returned by the authenticated subscription catalog.
- [x] Plan prices and currency remain unset until explicitly approved.
- [x] Subscription state is persisted per Wanger account with a unique user constraint.
- [x] Current subscription is owner-scoped and returned only to the authenticated user.
- [x] AI entitlement resolution uses an unexpired active subscription.
- [x] Explicit server-side plan overrides take precedence over user subscription state.
- [x] Subscription expiration resolves to Free.
- [x] Cancellation is scheduled for period end; current access remains active until then.
- [x] Sandbox checkout is restricted to test/development and explicit opt-in.
- [x] Production checkout fails closed even when the sandbox flag is accidentally set.
- [x] Activation/cancellation writes minimal append-only audit events.
- [x] Persian/English responsive subscription UI added.
- [x] Alembic migration 0015 added after migration 0014.

## Manual / external acceptance not claimed

- [ ] Select and contract with an international payment provider/merchant of record.
- [ ] Approve pricing, currency, tax, refund, cancellation and consumer disclosures.
- [ ] Configure production secrets and webhook signing secret outside Git.
- [ ] Implement provider checkout, signed/idempotent webhooks, payment reconciliation, refunds and failed-payment recovery.
- [ ] Validate the provider in isolated staging and complete real low-value test transactions.
- [ ] Define and enforce project, file-storage and seat quotas after product limits are approved.
- [ ] Verify billing operations and subscription lifecycle on real web and Telegram clients.

## Release rule

Do not claim that Wanger Architect can accept money or that a user has a real paid subscription. Sandbox activation creates no charge and is only a development/test simulation. Production checkout returns `billing_unavailable` until a real provider integration is implemented and accepted.
