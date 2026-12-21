# Deployment Strategy

Status: planning only. No server, domain, provider, bucket or pipeline has been provisioned.

Responsibility boundaries:
- GitHub: source control, reviews and CI/CD.
- Static frontend host: compiled React application.
- Backend host: FastAPI and bot.
- Database: PostgreSQL.
- Cache/job infrastructure: Redis where required.
- Object storage: S3-compatible provider; R2 is a candidate, not provisioned.

Separate local/staging/production configuration and bot tokens. Secrets stay server-side. Frontend artifacts contain no secrets and use environment-specific public API base URLs. Frontend/backend may deploy independently.

GitHub Pages is static-only, not backend/database/Redis/secrets. Before production selection, verify current terms/usage restrictions and support for SPA routing, custom domains, HTTPS, environment configuration and API connectivity. Record evidence and select fallback static host if unsuitable. No eligibility conclusion is made here.

Initial target is a single VPS with Docker Compose, Nginx/TLS, FastAPI, bot, PostgreSQL, Redis and storage adapter. Final provider/region/domain/sizing/costs require explicit user approval. Do not use Telegram Serverless or another Wanger bot's shared runtime.

Document BotFather setup, environment-specific bot tokens, Mini App URL, menu button, localized commands and idempotent webhook registration with secret_token. No production webhook changes without explicit approval.

Phase 5 CD deploys main only with manual approval. Verify frontend/backend connectivity after deploy. Backups require retention and an actually tested restore. Document recovery of pending object deletions. No paid resources or production deploy without explicit approval.
