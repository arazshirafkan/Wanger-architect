# Stacked Integration Review — Webhook Update Claim Regression

## Finding

The Phase 2 device-session branch added atomic Telegram update claim states:
- a unique claim token when a worker acquires an update;
- `processing` when another worker owns the live lease;
- `done` after successful dispatch.

The later stacked integration had reverted the Redis helper to a nullable claim token and treated every existing claim as a completed duplicate. That meant an update already being processed could be acknowledged as a duplicate or dispatched concurrently, depending on which helper/route revision was present.

## Root cause

PR #6 was based on an earlier Phase 2 device-session commit rather than the later branch head containing the webhook processing-state correction. The descendants therefore did not inherit all seven follow-up commits from PR #5.

## Correction in this follow-up

- Restore the atomic Redis Lua claim operation and explicit `done` / `processing` states.
- Acknowledge only `done` updates as duplicates.
- Return HTTP 503 with `Retry-After: 5` for `processing` updates so Telegram retries rather than receiving a false success.
- Keep the existing five-minute claim lease and compare-and-set completion/release behavior.
- Add Redis integration assertions for all three states and webhook route tests proving in-progress updates are not dispatched a second time.

## Remaining delivery boundaries

This is automated source/test coverage, not live Telegram delivery evidence. The five-minute lease is not a heartbeat; handlers must remain bounded and external side effects must be idempotent because a worker that exceeds the lease can still overlap with a retry. Live Bot API and deployed webhook acceptance remain separate staging gates.
