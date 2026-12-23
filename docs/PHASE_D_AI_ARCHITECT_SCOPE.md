# Phase D — AI Architect completion scope

Status: implementation candidate on `feat/phase-d-ai-architect`; automated acceptance is running and real provider acceptance remains blocked.

This phase extends the existing AI gateway. It does not replace the Phase 3 consent, usage-reservation, retention, ownership, or audit controls.

## Product outcomes

1. **Provider and model selection**
   - Server operators select one OpenAI-compatible provider adapter at a time (`openai_compatible`, OpenRouter, Groq, DeepSeek, Together, or Fireworks) using server-side environment configuration; the matching base URL and key remain server-only. This is not a simultaneous multi-provider profile router.
   - Users can select only enabled models from the server-published allowlist. API credentials and arbitrary provider URLs are never accepted from the browser or Telegram client.
   - Each request snapshots provider, model, capabilities, and price assumptions into its usage record.
   - Provider selection is unavailable when no provider is configured; there is no fake fallback response.

2. **Bilingual architectural conversation**
   - Persian and English prompts and replies are supported in the same conversation.
   - Conversation context is bounded, owner-scoped, and only persisted after separate explicit history consent.
   - The assistant follows the user's language where possible and labels assumptions and uncertainty.

3. **Usage, cost, and plan entitlements**
   - Enforce per-minute request rate limits and per-day/monthly request, token, and spend ceilings before provider invocation.
   - Enforce plan entitlements server-side, not in UI-only checks.
   - Initial tiers: Free, Student, Professional, Studio. Enterprise remains an administratively configured future tier.
   - Tier quotas are versioned in source. A user's tier is assigned through a trusted server-side user-ID override map; clients cannot self-upgrade. Changing quota amounts requires a reviewed configuration/code change.
   - This phase does not implement payment collection, checkout, or paid-resource provisioning. Accounts remain Free unless a trusted server-side override assigns a higher test entitlement.
   - Unknown provider outcomes remain reserved until reconciled against independent provider billing evidence.

4. **Architectural image analysis**
   - Accept only supported raster images (JPEG, PNG, WebP) with strict byte and pixel limits; reject SVG, animated images, PDFs, CAD/BIM files, and malformed content.
   - Validate MIME type from bytes, decode safely, strip metadata, and never persist image bytes as conversation content by default.
   - Obtain explicit external-processing consent for each image submission. Explain that the image is sent to the configured provider.
   - Only offer vision-capable models. If none are configured, return a clear unsupported-capability response.
   - Describe visible architectural elements and uncertainty; do not infer hidden dimensions, structural capacity, code compliance, or exact material properties.

5. **Design Brief generation**
   - Generate a structured, editable, copyable brief with project intent, users, spaces, area schedule, site/context, functional relationships, aesthetic direction, constraints, assumptions, open questions, and risks.
   - Mark unknown values as unknown rather than inventing them.
   - Provide bilingual output and allow copying/exporting. A generated brief is a draft, not a validated program or professional approval.

6. **Design decision support**
   - Help compare user-provided options against explicit criteria such as function, circulation, daylight, privacy, accessibility considerations, maintainability, cost, and sustainability.
   - Show criteria, weights, evidence, trade-offs, unknowns, and sensitivity to changed weights.
   - Never silently invent local regulations, site facts, prices, or engineering evidence. Do not present a weighted score as objective truth.

## Security and privacy invariants

- Keep provider secrets server-side. Never accept user-supplied base URLs, keys, or arbitrary model IDs.
- External processing and conversation-history storage are separate consents.
- Image processing requires explicit consent distinct from text consent.
- Enforce account ownership on every saved brief, conversation, and generated artifact.
- Do not log prompts, image bytes, provider credentials, or raw provider payloads.
- Apply request, image, token, cost, and context limits before external calls.
- Retain the existing preliminary-design disclaimer. No structural, legal, planning, accessibility, or code-compliance certification.

## Automated acceptance matrix

- Provider registry allowlist, unavailable provider, malformed configuration, and model capability tests.
- Fake OpenAI-compatible and vision provider HTTP tests; timeout, malformed response, token-usage-missing, and unknown-cost reconciliation tests.
- Cross-user isolation, consent bypass, client model tampering, plan-upgrade tampering, and concurrent budget reservation tests.
- Persian/English conversation and structured Design Brief validation tests.
- Image byte-signature, MIME spoofing, oversize, pixel-bomb, metadata stripping, unsupported format, and no-image-persistence tests.
- Decision matrix validation, missing-evidence handling, weight normalization, and sensitivity tests.
- Frontend browser E2E for provider/model selection, plan-limit states, image consent, brief editing, and decision comparison.
- Full backend/frontend CI, migration-from-empty and upgrade checks, dependency audit, Docker build, and post-merge CI.

## Release gates not satisfied by fake tests

Real provider billing/tokenizer verification, live image-provider acceptance, scheduler execution, staging privacy review, accessibility review, and manual Persian/English browser and Telegram Mini App checks must be reported separately. AI stays disabled until explicit budget and provider pricing are independently verified and configured.
