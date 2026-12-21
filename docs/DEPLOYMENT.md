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

- Source control, reviews and CI/CD: GitHub.
- Browser frontend: static React build.
- API and Telegram webhook: FastAPI service.
- Durable relational data: PostgreSQL.
- Ephemeral coordination, nonce and rate-limit state: Redis.
- Object storage: S3-compatible provider; no candidate has passed the current no-card review yet.

GitHub Pages is static-only, not backend/database/Redis/secrets. Every provider must be checked for current limits, card requirements, service terms, SPA routing, HTTPS, environment configuration and API connectivity before use.

### Evaluated free-tier candidates (21 December 2026)

| Component | Candidate | Published free allowance | Assessment |
| --- | --- | --- | --- |
| Browser frontend + same-origin API gateway | Cloudflare Pages + Pages Functions | Pages static hosting; Pages Functions use Workers Free limits, including 100,000 requests/day and 10 ms CPU per invocation | Best topology candidate because the browser can call `/api/*` on the exact frontend origin while a Function proxies to the API. Account card requirement is not yet conclusively verified, so provisioning remains blocked. |
| FastAPI + Telegram webhook | Render Web Service (Free) | 512 MB RAM; 750 free instance-hours per workspace/month; sleeps after 15 minutes idle and may take about one minute to wake | Candidate for temporary staging only. API must be reached through the same-origin proxy for browser requests. Not production-grade. |
| PostgreSQL | Neon Free | $0, no credit card, 100 CU-hours/month/project, 1 GB storage and 5 GB public transfer/project | Suitable for isolated staging data. Usage exhaustion suspends compute until the next billing period. Keep migrations and recovery testing explicit. |
| Redis | Upstash Redis Free | $0, no credit card, one database, 250 MB, 500K commands/month and 10 GB monthly bandwidth | Suitable for low-volume staging. Do not treat Redis as the durable source of truth; SQL remains authoritative for sessions and account data. |
| Static hosting alternative | Render Static Site | Free static hosting, HTTPS/TLS, custom response headers and rewrite rules | Not selected for this topology: separate `onrender.com` frontend/API hostnames do not provide a reliable same-site cookie boundary. |
| Static hosting alternative | Cloudflare Pages without Functions | Free static hosting; current limits include 500 builds/month and 20,000 files/site | Can serve the frontend, but browser-to-API calls still need a same-origin proxy or an approved custom domain. |

Render Free web services sleep after 15 minutes idle, wake on the next request (typically around one minute), have ephemeral local filesystems and share 750 free instance-hours per workspace/month. Render explicitly positions Free services for testing/hobby projects, not production. Render Free PostgreSQL expires after 30 days and Free Key Value is in-memory only, so neither should hold Wanger's staging database or Redis state.

**Important cookie boundary:** `onrender.com` is a Public Suffix List entry. Two unrelated services such as `frontend.onrender.com` and `api.onrender.com` must not be treated as same-site for the browser refresh-cookie design. Do not try to solve this by setting `Domain=.onrender.com`; browsers reject cookies scoped to a public suffix.

Neon Free explicitly states no credit card is required and does not pause a project merely for inactivity; compute scales to zero after five idle minutes. Upstash explicitly states no card is required for its Free Redis database. Do not add a payment method to either account: Upstash says adding the first payment method moves free resources to paid plans.

Sources checked:
- Render free services: https://render.com/docs/free
- Render no-card free-tier guidance: https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026
- Render static-site headers: https://render.com/docs/static-site-headers
- Neon pricing and free-tier terms: https://neon.com/pricing
- Upstash Redis free-tier and card requirements: https://upstash.com/docs/redis/overall/billing and https://upstash.com/docs/common/account/add-payment-method
- Cloudflare Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Cloudflare Pages limits and header behavior: https://developers.cloudflare.com/pages/platform/limits/ and https://developers.cloudflare.com/pages/configuration/headers/
- Public Suffix List cookie boundary evidence: https://publicsuffix.org/ and https://stackoverflow.com/questions/71889130/render-com-httponly-cookie-not-being-set-in-browser-storage-when-doing-res-cook

### Provisional staging topology (not provisioned)

- Browser frontend: one Cloudflare Pages hostname, for example `https://<project>.pages.dev`.
- Browser API path: same-origin `/api/*`, handled by a Pages Function.
- API upstream: a Render Web Service hostname stored only in the Pages Function's server-side environment configuration.
- PostgreSQL: Neon Free.
- Redis: Upstash Free.

The Pages Function must proxy the browser's API request to the Render API and return the upstream response to the browser. The browser therefore sees the Pages hostname for both the app and API, so the existing host-only HttpOnly refresh cookie and CSRF proof remain first-party/same-origin. The proxy must preserve the required Cookie, CSRF and Authorization headers and upstream Set-Cookie behavior, avoid forwarding unsafe hop-by-hop headers, and never expose the upstream URL or secrets in frontend assets. Telegram webhook requests can use the same proxy path or a separately configured server endpoint; no production webhook changes are allowed.

This is a topology proposal, not implemented or live-tested. Before provider acceptance, add the Pages Function proxy and automated tests for login, cookie set/refresh/rotation, CSRF rejection, logout, API errors and Telegram webhook forwarding. Keep the frontend API base URL same-origin. Pages Functions have a 100,000 requests/day Free limit and 10 ms CPU per invocation; the proxy must remain lightweight. Static `_headers` rules do not apply to responses generated by Pages Functions, so the Function must attach any required response headers to its own responses. Verify actual deployed HTTP responses.

Cloudflare Pages Free signup's payment-card requirement has not been conclusively verified from the official documentation checked. Do not create the account or provision Pages until the no-card requirement is confirmed. If it requires a card, stop and evaluate another same-origin hosting option; do not enter a card or start a trial.

The frontend's existing `public/_headers` file remains Cloudflare Pages-compatible for static responses. CSP stays Report-Only. The current `connect-src 'self'` assumption is compatible with a same-origin `/api/*` proxy. The Telegram Web `frame-ancestors` origin remains provisional until inspected in a live Telegram Web iframe tree. If another topology is selected, recalculate CSP, cookie and CORS policy from its actual origins rather than copying these assumptions.

### Staging limitations and stop conditions

- This topology is for provider acceptance and temporary staging, not production. Do not promise uptime or uninterrupted Telegram webhook processing on a sleeping free service.
- Render may suspend free services when workspace included bandwidth/build usage is exhausted; it may also suspend a free web service for unusually high service-initiated external traffic. Monitor usage and stop if a free limit is reached rather than enabling billing.
- Neon and Upstash free quotas are hard constraints. Never configure a paid upgrade, prepaid credits, auto-upgrade or payment method.
- No free object-storage choice has yet passed the same no-card and operational review. Keep object-storage acceptance blocked; do not substitute Render's ephemeral filesystem.
- Live Google OAuth requires a separately configured web OAuth client and authorized HTTPS origin. Telegram acceptance requires a dedicated test bot and webhook secret. Defer both until the final staging setup.
- CSP remains Report-Only. Do not enforce it until live Google sign-in, fonts, browser API calls and Telegram Mini App embedding have been tested on the real HTTPS origin.
- Do not use paid trials, paid services, paid domains, card-required plans, production credentials, or another Wanger bot's shared runtime.

## Local-to-staging release checklist

1. Confirm the provider still offers the stated free tier and no-card signup before creating anything.
2. Create isolated staging-only resources and secrets; never reuse production credentials.
3. Implement and test the same-origin API proxy before connecting browser authentication.
4. Configure exact origins, browser cookie attributes, CSRF behavior and CSP.
5. Configure Google OAuth and a dedicated Telegram test bot only after the HTTPS origin exists.
6. Apply Alembic migrations deliberately; verify health/readiness, auth, refresh/CSRF, calculations, webhook replay handling and account/session revocation.
7. Verify headers from real deployed responses, not only from built artifacts.
8. Test database recovery and document what happens when free quotas are exhausted.
9. Delete staging resources when no longer needed, without touching production.

Initial long-term target remains a single VPS with Docker Compose, Nginx/TLS, FastAPI, bot, PostgreSQL, Redis and storage adapter. This is a future architecture target, not an approved purchase. Final provider/region/domain/sizing/costs require explicit user approval. The current constraint is free services only; do not use Telegram Serverless or another Wanger bot's shared runtime.

## Identity and Telegram setup

Document BotFather setup, environment-specific bot tokens, Mini App URL, menu button, localized commands and idempotent webhook registration with `secret_token`. No production webhook changes without explicit approval. Live Google OAuth and Telegram acceptance require a public HTTPS origin; local mocks do not count as provider acceptance.

## Deployment and recovery

Phase 5 CD deploys main only with manual approval. Verify frontend/backend connectivity after deploy. Backups require retention and an actually tested restore. Document recovery of pending object deletions. No paid resources, paid trials, production deploy or production data migration without explicit approval.
