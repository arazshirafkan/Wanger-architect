# Wanger Architect

Wanger Architect is an early-stage bilingual (Persian/English) architecture workspace designed for access through:

- Telegram Bot
- Telegram Mini App
- Independent browser Web App

All channels are intended to use one shared backend, application logic, and central Wanger Architect account model.

## Authentication

Google Sign-In using OpenID Connect is mandatory before protected functionality is available in any channel. Telegram is a linked access channel and must not create a separate Telegram-only account.

## Project status

**Pre-implementation. Phase 0 documentation and repository inspection are in progress.**

This repository currently contains project guardrails and planning documentation, not a working application. A planned capability must never be represented as implemented until it has been built and verified.

## Documentation

- [Phase 0 repository inspection](docs/PHASE_0_INSPECTION.md)
- [Architecture decision log](docs/DECISIONS.md)
- [Roadmap](docs/ROADMAP.md)
- [Authoritative product brief](docs/PRODUCT_BRIEF.md) — pending insertion of the original approved brief and reconciled amendments.
- [Coding agent instructions](CLAUDE.md)

## Development principles

- Modular monolith; avoid premature microservices.
- Shared backend authorization and ownership enforcement across all channels.
- Keep domain logic independent of Telegram, HTTP, persistence, and UI.
- Keep secrets and production configuration out of Git.
- GitHub Pages is static hosting only, not a backend or database host.
- Report only tests and checks that were actually executed.

## Security

Never commit credentials, API keys, Google OAuth secrets, Telegram bot tokens, database URLs, private user data, or production configuration. Use .env.example for placeholder configuration names only.

## License

No license has been selected. All rights are reserved by default.
