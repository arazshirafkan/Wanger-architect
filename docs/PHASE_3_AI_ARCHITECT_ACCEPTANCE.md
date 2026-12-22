# Phase 3 — AI Architect Acceptance

## Preconditions

- Use an isolated staging environment after the parent foundation/auth stack is reviewed and merged.
- Keep `AI_ENABLED=false` until provider pricing, tokenizer assumptions, and an explicit budget are reviewed.
- Use a dedicated staging provider credential stored only in the provider's secret manager.
- Never paste tokens, cookies, ID tokens, or provider credentials into chat, issues, or pull requests.\n- Configure a unique 32+ character `AI_MAINTENANCE_TOKEN` only in the backend secret manager before enabling the scheduler.

## Automated checks

The candidate CI covers mocked provider transport, PostgreSQL reservation/conversation behavior, authentication and consent gates, bounded history, account-deletion behavior, frontend TypeScript/build, and browser E2E contracts. Re-run the complete CI on the final phase branch before accepting it.

## Staging acceptance checklist

- [ ] No AI request succeeds while AI is disabled.
- [ ] Missing external-processing consent is rejected before provider invocation.
- [ ] Saving a conversation requires separate history-storage consent.
- [ ] A user cannot read, continue, or delete another user's conversation.
- [ ] Delete-one, delete-all, expiry hiding, and account deletion remove stored message content.
- [ ] Provider timeout/ambiguous outcomes remain charged as unknown; reconciliation requires independent billing evidence, a non-secret evidence reference and an audited event.\n- [ ] The scheduled cleanup endpoint rejects missing/invalid credentials and a real daily scheduler run succeeds through the trusted Pages proxy.\n- [ ] Scheduler alerting for failed or missed cleanup runs is configured and tested.
- [ ] Monthly per-user and shared spend caps remain enforced under concurrent requests.
- [ ] Provider prices and reservation estimates match the selected provider's current pricing/tokenization assumptions.
- [ ] Recurring expiry cleanup is scheduled and its execution/alerting is evidenced.
- [ ] Persian/English UI, keyboard navigation, narrow viewport and real Telegram Mini App behavior are manually checked.
- [ ] AI output disclaimer remains visible and no UI claims regulatory or structural approval.

## Operations details\n\nFollow `docs/AI_OPERATIONS.md` for the HTTP cleanup contract, scheduler configuration, token rotation, evidence-reference requirements and operator reconciliation steps. The endpoint code does not provision a scheduler or secret.\n\n## Stop conditions

Stop if consent can be bypassed, cross-user access is possible, secrets appear in logs/client bundles, usage accounting can exceed configured ceilings, or expired/deleted content remains user-accessible. Do not enable AI publicly on the basis of mocked tests alone.
