# Deployment Strategy

Status: the bilingual public static preview and the isolated Render staging API are deployed. The API deployment is reported Live, and Render application logs show repeated HTTP 200 responses from `/api/v1/ready`. The readiness route checks the configured PostgreSQL and Redis dependencies. Independent external endpoint verification and full provider acceptance are still outstanding. The authenticated application is not production-ready.

## Current deployment inventory — 24 December 2026

- **Static preview:** https://wanger-architect-public-preview.onrender.com/ (English/Persian static pages only; not the authenticated workspace).
- **Staging API:** https://wanger-architect-staging-api.onrender.com; Render deployment `dep-dcm4amegekts738bvla0` is reported Live; auto-deploy is disabled.
- **Staging PostgreSQL:** Render Free PostgreSQL 18 in Frankfurt; expires 22 January 2027; no managed backups.
- **Staging Redis-compatible cache:** Render Free Key Value in Frankfurt; persistence is disabled.
- **Cloudflare Pages:** same-origin proxy source and automated tests exist, but no Pages project/runtime is deployed.
- **Object storage, external backup destination, real OAuth/Telegram credentials and alert recipient:** not provisioned/accepted.

The temporary Free database and volatile cache are staging-only. Do not store real user data or documents there. Older inventory statements later in this document describe earlier checkpoints and are superseded by this dated inventory. No paid resource, payment method, paid trial, production deployment or production credential change is authorized.

## Environment boundaries

- **Local development:** Docker Compose on the developer machine.
- **Staging:** isolated provider data stores exist in Render Frankfurt; API and browser frontend deployment remain pending. CI also provides an isolated local Docker staging simulation.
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
| Browser frontend + same-origin API gateway | Cloudflare Pages + Pages Functions | Pages static hosting; Pages Functions use Workers Free limits, including 100,000 requests/day and 10 ms CPU per invocation | Best topology candidate because the browser can call `/api/*` on the exact frontend origin while a Function proxies to the API. Cloudflare Pages is advertised as free with no credit card required; no account or project has been created. |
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

The Pages Function proxies the browser's API request to the Render API and returns the upstream response to the browser. The browser therefore sees the Pages hostname for both the app and API, so the existing host-only HttpOnly refresh cookie and CSRF proof remain first-party/same-origin. The proxy preserves Cookie, CSRF and Authorization headers, preserves each upstream Set-Cookie header separately, removes hop-by-hop and untrusted client-forwarding headers, disables caching, and never exposes the upstream URL or secrets in frontend assets. It also requires a random shared secret of at least 32 characters: configure the same value as the Pages Function secret `API_PROXY_SECRET` and the Render environment variable `PAGES_PROXY_SECRET`. FastAPI rejects direct `/api/*` requests without this secret in both Staging and Production (liveness/readiness routes remain available to the platform health checker). The Function forwards Cloudflare's edge-provided `CF-Connecting-IP` as `X-Wanger-Client-IP`; FastAPI trusts it only after the proxy secret is validated, so the Google login rate limits remain per visitor rather than collapsing onto the Render/Worker egress address. The proxy is limited to `/api/*`; Telegram webhook forwarding is not included in this change and remains a separate staging decision. No production webhook changes are allowed.

The same-origin proxy is now implemented in `frontend/functions/api/[[path]].js`; `frontend/public/_routes.json` sends only `/api/*` through Pages Functions and leaves static assets on the static path. Automated Node tests cover API path/query/body forwarding, Cookie, CSRF and Authorization headers, preservation of multiple `Set-Cookie` headers, no-store/security headers, invalid upstream configuration, unsupported paths/methods, upstream failures and unexpected redirects. These tests run in CI. The proxy has not been run inside the live Cloudflare Pages runtime or tested against a deployed Render API, so provider acceptance remains outstanding. Keep `VITE_API_BASE_URL` empty in the Pages staging build so the browser uses same-origin `/api/*`; set `API_ORIGIN` only as a server-side Pages Function environment variable to the HTTPS Render API origin. Pages Functions have a 100,000 requests/day Free limit and 10 ms CPU per invocation; the proxy must remain lightweight. Static `_headers` rules do not apply to responses generated by Pages Functions, so the Function adds no-store and baseline security headers directly. The CSP Report-Only policy remains on static frontend responses; inspect actual deployed HTTP responses before acceptance.

Cloudflare advertises Pages as a free service with no credit card required (https://www.cloudflare.com/products/pages/). This satisfies the stated no-card eligibility criterion for a future staging setup, but it does not authorize provisioning or deployment. Recheck the signup flow before creating resources and stop if the actual account flow requests a payment method.

The frontend's existing `public/_headers` file remains Cloudflare Pages-compatible for static responses. Pages Function responses do not inherit `_headers`; the proxy adds baseline security and no-store headers itself. CSP stays Report-Only on the static frontend document. The current `connect-src 'self'` assumption is compatible with a same-origin `/api/*` proxy. The Telegram Web `frame-ancestors` origin remains provisional until inspected in a live Telegram Web iframe tree. If another topology is selected, recalculate CSP, cookie and CORS policy from its actual origins rather than copying these assumptions.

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
3. The same-origin API proxy is implemented and unit-tested; run it in the actual Pages runtime and verify Set-Cookie, CSRF, refresh rotation and logout against the isolated staging API before connecting real providers.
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


## AI conversation retention operations (Draft PR #16)

The API defaults to a 30-day sliding expiry for saved AI conversations. Expired conversations are immediately excluded from user-facing reads. User access to the conversation endpoints also physically removes that user's expired records. An active administrator can run `DELETE /api/v1/ai/admin/conversations/expired` to purge expired rows globally; the operation records an audit event containing only the deletion count.

**Before public launch:** configure and test a recurring cleanup invocation using an approved free scheduler/operations environment and a least-privilege admin credential. Do not place a long-lived admin access token in repository variables or expose it to frontend code. If no safe free scheduler and secret-handling arrangement is available, retain this as a release blocker rather than leaving expired content indefinitely in storage.



## Phase 2 staging blueprint preparation

The repository root `render.yaml` now targets `main` for the single isolated Render Free Docker web service in Frankfurt; auto-deploy remains disabled. The existing Render Blueprint resource may still point to its previous `phase-2-staging-readiness` branch until it is explicitly retargeted and re-planned in the confirmed workspace. The service uses `/api/v1/health` as its liveness health check; `/api/v1/ready` remains the dependency readiness gate and declares database, Redis, application, proxy, Google and Telegram settings as manual environment entries. The Blueprint deliberately does not create Render PostgreSQL or Key Value resources: Render's free database expires and free Key Value is in-memory, so the planned durable stores remain Neon Free and Upstash Free.

The Blueprint has not been applied. It must first be planned and reviewed in Render; provisioning requires a separate explicit approval after the resource plan and any costs are inspected. No paid resources, payment method, paid trial or auto-upgrade may be accepted. The connected Render workspace inspected for Phase 2 currently contains only the unrelated Wanger Security service; no Wanger Architect resources were found.

The API now requires `PAGES_PROXY_SECRET` with at least 32 characters in both `staging` and `production`. This closes the configuration gap where a Production deployment could omit the trusted-proxy secret and therefore skip direct API gateway enforcement. Automated configuration and middleware tests cover both environments.



### Free Render migration constraint

Render Free web services do not support pre-deploy commands or SSH/shell access. The staging Blueprint therefore overrides the Docker command to run `alembic upgrade head` before starting Uvicorn. This is explicitly limited to the single-instance, isolated staging service with auto-deploy disabled; the migration command is idempotent and a failed migration prevents the service from becoming healthy. The Docker image now includes `alembic.ini` and the migration directory, and CI verifies both are present and that Alembic can enumerate the migration head.

This startup migration behavior is **not** the production release strategy. Production must use a reviewed, separately executed migration step before deployment, not migrations on every application startup. Render Free has no pre-deploy hook, so do not treat it as a production deployment platform.


## Latest Render Blueprint plan — 22 December 2026

The previous plan reference from 22 December is stale and must not be reused. A fresh Blueprint `exs-dcm3li56e07s73c61eeg` was created from `main` and planned successfully at https://dashboard.render.com/blueprint/exs-dcm3li56e07s73c61eeg/sync/exe-dcm3lid6e07s73c61fk0. It proposes adopting the existing Free PostgreSQL and Key Value resources and creating only one Free Frankfurt Docker API service. Auto-deploy is disabled, no manual environment values are required, and no resource changes have been applied. The exact plan must be reviewed before approval. Do not accept any paid resource, payment method, paid trial or auto-upgrade.


## Phase I release-infrastructure implementation (23 December 2026)

The source repository now includes encrypted staging PostgreSQL backup and isolated restore helpers, a synthetic HTTPS monitor, a scheduled GitHub Actions monitor (inactive until `STAGING_BASE_URL` is configured), a bounded manual k6 workflow, CodeQL security analysis and CI boot/readiness simulation using disposable PostgreSQL and Redis. The CI path also exercises encrypted backup, checksum verification and restore into a separate empty database.

These additions improve release tooling; they do not by themselves deploy the app. Provider inspection on 24 December found the unrelated `Wanger-sec` service plus the two existing Wanger Architect Free datastores described above, but no Wanger Architect API service, Cloudflare Pages project, approved Blueprint, Neon/Upstash resources, staging OAuth client, Telegram test bot, object storage, alert route or external backup destination. The PostgreSQL IP allowlist is empty, and a read-only SQL probe was refused; the allowlist was not modified.

The Render Free API remains a candidate for temporary backend staging only. The updated Blueprint must use the existing database and Key Value by exact resource name, keep auto-deploy disabled, generate unique secrets server-side, use fake Google/Telegram identifiers only for fail-closed synthetic checks, and opt into ephemeral local file storage only for non-user test data. This does not constitute live Google/Telegram or object-storage acceptance. No paid resource, payment method, paid trial, production credential, production deploy or automatic billing change is permitted.

See `docs/PHASE_I_PROGRESS.md`, `docs/PHASE_I_ACCEPTANCE.md` and `docs/INFRASTRUCTURE_OPERATIONS.md`.


## Live provider inventory — 24 December 2026

- Render workspace: one unrelated `Wanger-sec` web service; two Wanger Architect Free data stores exist in Frankfurt.
- PostgreSQL: `wanger-architect-staging-db`, version 18, status available, created 23 December 2026, expires 22 January 2027. Free tier has no managed backups.
- Key Value: `wanger-architect-staging-kv`, status available, persistence off; all data is volatile.
- No Wanger Architect API service, Cloudflare Pages project, active Render Blueprint, public staging origin, real OAuth client, Telegram test bot, S3-compatible bucket, alert route or external backup destination is configured.
- The PostgreSQL allowlist remains empty. A provider-side read-only SQL query was blocked by that allowlist; no network rule was changed.
- The long-term deployment target remains the user's self-hosted VPS with Docker Compose, Nginx/TLS, FastAPI, PostgreSQL, Redis and an S3-compatible storage adapter. No Telegram Serverless deployment or paid infrastructure is authorized.

