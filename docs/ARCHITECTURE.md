# Architecture

Status: approved target architecture; no implementation is claimed.

Wanger Architect is a modular monolith: one codebase, one primary PostgreSQL database and feature-first modules. Telegram Bot, Telegram Mini App and independent browser Web Application are adapters over shared backend application services. One shared frontend codebase is used wherever practical. Browser operation must not require Telegram.

~~~text
Telegram Bot ─────┐
Telegram Mini App ├── Shared API / Application Services
Browser Web App ──┘             │
                         Domain Modules
                               │
                    PostgreSQL / Redis
                               │
                    S3-compatible storage
~~~

Module boundaries: each feature owns models/schemas/repository/service/routes. Modules call one another through services, not direct table reads. Calculation engine is pure and independent of DB, network and localization. Worker is added only when a real background job exists.

Identity: mandatory Google OIDC in every channel; verified Google sub maps to one internal Wanger account. Telegram is linked only after proof of control. Validate initData server-side in Telegram, but it does not replace Google authentication. Account linking/unlinking is conflict-safe and audited.

Frontend: one shared React/TypeScript application with environment adapters. Telegram SDK is optional outside Telegram. Screens, calculators, forms and business behavior are shared. Responsive desktop/tablet/mobile, RTL/LTR, themes and accessible interactions.

File deletion: use active → pending_deletion → deleted or outbox equivalent. Keep metadata until object deletion is confirmed. Failed deletions remain observable and retryable; document permanent-failure escalation and recovery in DATABASE.md.

Hosting: GitHub is source/CI only. Static frontend, API, PostgreSQL, Redis and object storage are separate responsibilities. GitHub Pages is static only; verify current terms and technical limitations before selecting it. No provider, region, domain or paid service is selected.

Open technical decisions: provider/region, domain, R2 configuration, Google OAuth client, webhook process topology and queue choice. Record decisions before implementation.
