# Wanger Architect — Admin Action Policy

Status: proposed policy for product-owner approval. This document does not authorize implementation of destructive or high-impact admin endpoints.

## Security principles

- Deny by default. Every action must have an explicit permission.
- Admin status is bootstrapped only from the server-side allowlist of verified Google OIDC subjects.
- Email, Telegram username, client-supplied role, and frontend visibility are never authorization evidence.
- Every privileged action requires an authenticated active account, explicit permission, schema validation, rate limiting, and an audit event.
- Audit records must not contain credentials, raw tokens, email addresses, message bodies, or file contents.
- No operator may grant themselves a privilege through a normal user-facing API.
- Sensitive operations must not be callable through Telegram chat commands.

## Proposed permission groups

| Permission | Intended action | Default |
| --- | --- | --- |
| admin.audit.read | Read bounded, minimized audit events | Existing admin role |
| admin.users.read | Read minimized account status and internal ID | Not granted |
| admin.users.suspend | Suspend an account with mandatory reason | Not granted |
| admin.users.restore | Restore a suspended account with mandatory reason | Not granted |
| admin.roles.grant | Grant a named non-owner role | Not granted |
| admin.roles.revoke | Revoke a named role | Not granted |
| admin.files.quarantine | Quarantine an unsafe file pending review | Not granted |
| admin.files.delete | Permanently delete a file after policy checks | Not granted |

## Actions excluded from ordinary admin access

- Changing the primary owner or transferring ownership.
- Editing or deleting audit events.
- Reading private project contents, AI conversations, uploaded document contents, or user secrets.
- Arbitrary SQL, shell, deployment, environment-variable, or secret-management operations.
- Deleting a user while bypassing the account-deletion workflow.
- Granting or revoking the operator's own privileges.

These require separate break-glass or infrastructure procedures, with independent approval and external audit.

## Required safeguards

- Every action has a dedicated permission, not a broad generic "admin" check.
- Require a reason field with length limits for suspension, restoration, role changes, quarantine and deletion.
- Require recent re-authentication for destructive actions.
- Use idempotency keys for retryable mutations.
- Write the audit event in the same database transaction as the mutation.
- Return generic responses that do not disclose whether a protected account exists.
- Rate-limit each operator/action pair.
- Keep audit reads paginated and bounded; do not expose metadata by default.
- Alert on role changes, repeated denied actions, and destructive operations.
- Add integration tests for unauthorized users, authorized operators, self-escalation, cross-account access, duplicate requests and audit atomicity.

## Approval required

Before implementing any write endpoint, the product owner must approve:
1. Which permission groups are enabled.
2. Which trusted Google subjects may receive each permission.
3. Whether a second operator must approve destructive actions.
4. Suspension appeal and restoration rules.
5. Retention and escalation rules for administrative audit events.

Until approval, only the existing read-only audit endpoint remains enabled.
