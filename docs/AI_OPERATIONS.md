# AI Operations — Retention Cleanup and Usage Reconciliation

## Expired conversation cleanup

Expired conversations are hidden immediately by owner-scoped API queries. Physical deletion must also run for inactive users; user activity alone is not a retention schedule.

### Endpoint

- Method: `POST`
- Path: `/api/v1/ai/maintenance/conversations/expired`
- Header: `X-Wanger-AI-Maintenance-Key: <AI_MAINTENANCE_TOKEN>`
- Body: none
- Success response: `{"deleted_count": <integer>}`

The endpoint deletes all conversations whose `expires_at` is at or before the current UTC time. Message rows are removed by the database foreign-key cascade. Each run writes an audit event containing the deletion count and no conversation content.

### Scheduler setup

1. Generate a unique random token with at least 32 characters. Do not reuse the app secret, Pages proxy secret, Telegram secret, or any provider credential.
2. Store it as `AI_MAINTENANCE_TOKEN` in the backend provider's secret manager. Never commit it or put it in a frontend `VITE_*` variable.
3. Configure an approved external HTTP scheduler to POST the endpoint once per day, for example at 03:15 UTC. Call the public Pages API path so the trusted Pages proxy adds its backend authentication header; do not expose the backend proxy secret to the scheduler.
4. Configure the scheduler's secret header store with `X-Wanger-AI-MAINTENANCE-KEY`. Do not put the token in the URL, query string, request body, or job name.
5. Verify one successful run and record its timestamp and `deleted_count`. Configure an alert for non-2xx responses or missed runs. The endpoint is idempotent.
6. Rotate the token in both systems if the scheduler credential is exposed. Remove the scheduler and secret when the environment is decommissioned.

A 403 response means the token is missing, unconfigured, or invalid. A 5xx response should be treated as a failed cleanup, not as success. The endpoint intentionally does not reveal which token check failed.

No scheduler is provisioned by this repository change. Select and configure one only after reviewing its cost, privacy and account requirements.

## Unknown provider usage reconciliation

A provider timeout or ambiguous response is recorded as `unknown`; its reserved cost remains counted against the shared monthly ceiling. Do not release that reservation merely because the user did not receive an answer.

1. An active administrator lists unknown reservations using `GET /api/v1/ai/admin/usage/unknown`.
2. Independently inspect the provider's billing/usage record outside Wanger Architect.
3. Copy the verified input and output token counts and a non-secret evidence reference (invoice/usage record identifier) into `POST /api/v1/ai/admin/usage/{reservation_id}/reconcile`.
4. The reconciliation event records the administrator, reservation, token counts, calculated cost and evidence reference. Never put API keys, access tokens, customer prompts or raw billing exports into the evidence reference.
5. Recheck the monthly budget after reconciliation. If the actual cost exceeds the original reserve, future requests remain blocked until the configured ceiling has room.

The API cannot independently verify provider billing. The evidence reference improves auditability but is not proof by itself.

## AI provider launch gate

Keep `AI_ENABLED=false` until a provider is deliberately selected, its current tokenizer and pricing are verified, and the budget and price settings are approved. Do not enable a paid provider or start a paid trial as part of this phase.
