# Wanger Architect Threat Model

Status: initial engineering threat model for the current modular-monolith scope. It is not a penetration-test report or security certification.

## Assets
- Google-linked Wanger identities, sessions and refresh-token families.
- User projects, notes, tasks, documents and AI conversation content.
- S3-compatible object bytes and their storage-key metadata.
- Append-only audit events and AI usage reservations.
- Server-side provider credentials, database credentials, proxy and maintenance secrets.
- Availability and integrity of PostgreSQL, Redis, API and object storage.

## Trust boundaries
1. Browser / Telegram clients → Cloudflare Pages proxy → FastAPI API.
2. FastAPI → PostgreSQL and Redis.
3. FastAPI → S3-compatible object storage.
4. FastAPI → external Google and AI providers.
5. External scheduler/operator → maintenance endpoints.

## Threats and controls
- Account/session theft: Google OIDC, opaque sessions, hashed refresh tokens, rotation/replay revocation, HttpOnly browser refresh cookie and CSRF proof.
- Cross-account object access: owner ID enforced in database queries; non-owned resources return 404; test with distinct accounts.
- Malicious uploads: strict size cap, signature detection, MIME match, safe filename and random object key. Residual risk: no malware scanning or EXIF stripping.
- Storage-key disclosure: keys are random UUID paths and are never accepted from clients; downloads are owner-authorized and no-store.
- Deletion race/data loss: durable pending state retained until idempotent storage delete succeeds; row locks, retry/backoff, failure state and operator requeue.
- Quota race: transaction advisory lock serializes per-account quota reservations.
- Maintenance endpoint abuse: distinct high-entropy secret, constant-time comparison, bounded batch size and no secret in query strings.
- Audit data leakage: minimal metadata, append-only trigger and no document content in audit records.
- Secret exposure: server-side settings and request-log redaction. Residual risk: automated repository secret scanning is not configured in this branch.
- Provider outage: fail closed for protected operations; storage deletion remains queued for retry.

## Residual risks
- A scheduler and alert route are not provisioned or tested.
- The S3 adapter fails closed when bucket versioning is Enabled or Suspended and verifies absence with HEAD after DeleteObject. S3-compatible providers still differ in versioning, retention and consistency; verify the selected provider and bucket policy.
- Upload storage may succeed while the following database commit fails and compensating object deletion also fails. This rare orphan-object window needs periodic provider inventory reconciliation before production.
- No malware scanning, EXIF removal, independent penetration test, container scan, load test or accessibility audit is claimed.
- Backups may retain data after account deletion until their documented expiry; exact retention and legal basis require review.
- AI provider pricing/tokenizer and live external processing acceptance remain separate launch gates.

## Security invariants
- Never trust client-supplied owner IDs or storage keys.
- Never delete the only object locator before confirmed object deletion.
- Never expose maintenance secrets in logs, URLs, frontend variables or Git.
- Never claim production readiness from green CI alone.
- No production deployment or paid resource provisioning without explicit approval.
