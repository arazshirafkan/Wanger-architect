# Deployment Strategy

Status: planning only. No server, domain, provider, bucket or pipeline has been provisioned.

## Environment boundaries

- **Local development:** Docker Compose on the developer machine.
- **Staging:** isolated public or private test environment; not provisioned yet.
- **Production:** separate credentials, data, infrastructure and deployment approvals.

Never reuse production bot tokens, OAuth clients, databases, Redis instances or object storage in local development or staging. Secrets stay server-side. Frontend artifacts contain no secrets and use environment-specific public API base URLs. Frontend/backend may deploy independently.

## Local Docker Compose safety

The root `compose.yaml` is for local development only. Published ports are bound to `127.0.0.1` so PostgreSQL, Redis and the API are not exposed on every network interface. Its development database password is intentionally simple and is **not suitable for staging or production**.

Do not copy the local Compose file unchanged to a public host. A remote environment must use unique high-entropy credentials, private database/cache networking with no public ports, explicit CORS origins, HTTPS termination, isolated persistent volumes and a separately managed secret store. Run migrations deliberately as a release step; do not silently migrate production on every application startup.

## Hosting boundaries and free staging candidates

- GitHub: source control, reviews and CI/CD.
- Static frontend host: compiled React application.
- Backend host: FastAPI and bot.
- Database: PostgreSQL.
- Cache/job infrastructure: Redis where required.
- Object storage: S3-compatible provider; R2 remains a candidate, not provisioned.

GitHub Pages is static-only, not backend/database/Redis/secrets. Every provider must be checked for current limits, card requirements, service terms, SPA routing, HTTPS, environment configuration and API connectivity before use.

### Evaluated free-tier candidates (21 December 2026)

| Component | Candidate | Published free allowance | Assessment |
| --- | --- | --- | --- |
| React static site | Render Static Site | Free static hosting, HTTPS/TLS, custom response headers and rewrite rules | Best fit for the first staging topology. Render's free-plan guidance says no card is required. |
| FastAPI + Telegram webhook | Render Web Service (Free) | 512 MB RAM; 750 free instance-hours per workspace/month; sleeps after 15 minutes idle and may take about one minute to wake | Acceptable for temporary acceptance testing only. Not production-grade; cold starts and shared workspace hours are real constraints. |
| PostgreSQL | Neon Free | $0, no credit card, 100 CU-hours/month/project, 1 GB storage and 5 GB public transfer/project | Suitable for isolated staging data. Usage exhaustion suspends compute until the next billing period. Keep migrations and backups/recovery testing explicit. |
| Redis | Upstash Redis Free | $0, no credit card, one database, 250 MB, 500K commands/month and 10 GB monthly bandwidth | Suitable for low-volume staging. Do not treat Redis as the durable source of truth; SQL remains authoritative for sessions and account data. |
| Static hosting alternative | Cloudflare Pages | Free static hosting; current limits include 500 builds/month and 20,000 files/site | Technically viable, but Render gives a simpler same-site hostname arrangement with the API. Card requirement was not conclusively verified, so it is not the selected candidate. |

Render Free web services sleep after 15 minutes idle, wake on the next request (typically around one minute), have ephemeral local filesystems and share 750 free instance-hours per workspace/month. Render explicitly says Free services are for testing/hobby projects, not production. Render Free PostgreSQL expires after 30 days and Free Key Value is in-memory only, so neither should hold Wanger's staging database or Redis state.

Neon Free explicitly states no credit card is required and does not pause a project merely for inactivity; compute scales to zero after five idle minutes. Upstash explicitly states no card is required for its Free Redis database. Do not add a payment method to either account: Upstash says adding the first payment method moves free resources to paid plans.

Sources checked:
- Render free services: https://render.com/docs/free
- Render no-card free-tier guidance: https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026
- Render static-site headers: https://render.com/docs/static-site-headers
- Neon pricing and free-tier terms: https://neon.com/pricing
- Upstash Redis free-tier and card requirements: https://upstash.com/docs/redis/overall/billing and https://upstash.com/docs/common/account/add-payment-method
- Cloudflare Pages limits: https://developers.cloudflare.com/pages/platform/limits/

### Provisional staging topology (not provisioned)

Use two Render hostnames under the same `onrender.com` site boundary:
- Frontend: `https://<frontend-name>.onrender.com`
- API/webhook: `https://<api-name>.onrender.com`

Different subdomains under the same HTTPS site are same-site for browser cookie policy. Keep the refresh cookie host-only on the API hostname, Secure and HttpOnly; continue the existing CSRF cookie/header proof; use credentialed browser fetches and an exact CORS allowlist for the frontend origin. Do not broaden cookie Domain to all of `onrender.com`. Mini App token handling remains unchanged.

This arrangement avoids the unrelated-site cookie failure that would occur with a `pages.dev` frontend calling an `onrender.com` API. It does not remove the need for exact CORS configuration or CSP `connect-src` to include the API origin. Render static-site response headers are configured through the Render dashboard or a Render Blueprint `headers` section; the repository's `public/_headers` file is Cloudflare Pages-specific and is not automatically applied by Render. If Render is selected, translate the complete Report-Only CSP and other headers into Render's native header rules and verify the actual HTTP responses.

The frontend and API names are placeholders, not selected hostnames. No service has been created and no provider account has been changed.

### Staging limitations and stop conditions

- This topology is for provider acceptance and temporary staging, not production. Do not promise uptime or uninterrupted Telegram webhook processing on a sleeping free service.
- Render may suspend free services when workspace included bandwidth/build usage is exhausted; it may also suspend a free web service for unusually high service-initiated external traffic. Monitor usage and stop if a free limit is reached rather than enabling billing.
- Neon and Upstash free quotas are hard constraints. Never configure a paid upgrade, prepaid credits, auto-upgrade or payment method.
- No free object-storage choice has yet passed the same no-card and operational review. Keep object-storage acceptance blocked; do not substitute Render's ephemeral filesystem.
- Live Google OAuth requires a separately configured web OAuth client and authorized HTTPS origin. Telegram acceptance requires a dedicated test bot and webhook secret. Defer both until the final staging setup.
- CSP remains Report-Only. Do not enforce it until live Google sign-in, fonts, browser API calls and Telegram Mini App embedding have been tested on the real HTTPS origin. The Telegram Web `frame-ancestors` origin remains provisional until inspected in a live Telegram Web iframe tree.
- Do not use paid trials, paid services, paid domains, card-required plans, production credentials, or another Wanger bot's shared runtime.

## Local-to-staging release checklist

1. Confirm the provider still offers the stated free tier and no-card signup before creating anything.
2. Create isolated staging-only resources and secrets; never reuse production credentials.
3. Configure exact frontend origin, API CORS allowlist, browser cookie attributes and CSP origins.
4. Configure Google OAuth and a dedicated Telegram test bot only after the HTTPS origin exists.
5. Apply Alembic migrations deliberately; verify health/readiness, auth, refresh/CSRF, calculations, webhook replay handling and account/session revocation.
6. Verify headers from real deployed responses, not only from built artifacts.
7. Test a database restore and document what happens when free quotas are exhausted.
8. Delete staging resources when no longer needed, without touching production.

Initial long-term target remains a single VPS with Docker Compose, Nginx/TLS, FastAPI, bot, PostgreSQL, Redis and storage adapter. This is a future architecture target, not an approved purchase. Final provider/region/domain/sizing/costs require explicit user approval. The current constraint is free services only; do not use Telegram Serverless or another Wanger bot's shared runtime.

## Identity and Telegram setup

Document BotFather setup, environment-specific bot tokens, Mini App URL, menu button, localized commands and idempotent webhook registration with `secret_token`. No production webhook changes without explicit approval. Live Google OAuth and Telegram acceptance require a public HTTPS origin; local mocks do not count as provider acceptance.

## Deployment and recovery

Phase 5 CD deploys main only with manual approval. Verify frontend/backend connectivity after deploy. Backups require retention and an actually tested restore. Document recovery of pending object deletions. No paid resources, paid trials, production deploy or production data migration without explicit approval.
