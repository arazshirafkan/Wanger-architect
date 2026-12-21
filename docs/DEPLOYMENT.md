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

## Hosting boundaries and candidates

- GitHub: source control, reviews and CI/CD.
- Static frontend host: compiled React application.
- Backend host: FastAPI and bot.
- Database: PostgreSQL.
- Cache/job infrastructure: Redis where required.
- Object storage: S3-compatible provider; R2 is a candidate, not provisioned.

GitHub Pages is static-only, not backend/database/Redis/secrets. Before selecting a static host, verify current terms/usage restrictions and support for SPA routing, HTTPS, environment configuration and API connectivity. Record evidence and select a fallback if unsuitable. No eligibility conclusion is made here.

The frontend includes `public/_headers`, a Cloudflare Pages-compatible response-header file. Cloudflare Pages is only a static-host candidate, not selected or provisioned. Verify the current free-plan limits, whether a payment card is required, SPA fallback behavior and the chosen deployment's handling of `_headers` before use. Other hosts may require translating the same policy into their own header configuration. The CSP is Report-Only; do not promote it to enforcement until Google sign-in, fonts, browser API calls and Telegram Mini App embedding have been tested on the real HTTPS origin. The current policy assumes a same-origin API or reverse proxy; a separately hosted API requires its exact origin in `connect-src`.

Initial target is a single VPS with Docker Compose, Nginx/TLS, FastAPI, bot, PostgreSQL, Redis and storage adapter. This is a future architecture target, not an approved purchase. Final provider/region/domain/sizing/costs require explicit user approval. The current constraint is free services only; do not use Telegram Serverless or another Wanger bot's shared runtime.

## Identity and Telegram setup

Document BotFather setup, environment-specific bot tokens, Mini App URL, menu button, localized commands and idempotent webhook registration with `secret_token`. No production webhook changes without explicit approval. Live Google OAuth and Telegram acceptance require a public HTTPS origin; local mocks do not count as provider acceptance.

## Deployment and recovery

Phase 5 CD deploys main only with manual approval. Verify frontend/backend connectivity after deploy. Backups require retention and an actually tested restore. Document recovery of pending object deletions. No paid resources, paid trials, production deploy or production data migration without explicit approval.
