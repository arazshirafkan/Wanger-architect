# Wanger Architect

Wanger Architect is a bilingual Persian/English architecture workspace accessible through Telegram Bot, Telegram Mini App and an independent browser Web Application. The browser app does not require Telegram. All channels share one backend, domain/business logic, authorization model, central Wanger account and data.

## Authentication
Google Sign-In using OpenID Connect is mandatory before protected functionality in every channel. Telegram is a linked access channel, not a separate account. Telegram initData is still validated server-side. Forced Telegram channel joining is prohibited.

## Scope
Approved capabilities: architecture calculations, AI-assisted workflows when enabled, project management, secure documents/files and account preferences. Design Studio, Materials & Standards, Academy, payments, remote Hub, CAD/BIM and 3D modeling remain out of scope until separately specified and approved.

## Status
Pre-implementation. Phase 0 documentation is prepared for user review. This repository contains planning documentation, not a working application. Never represent planned capabilities as implemented.

## Documentation
- PRODUCT_BRIEF.md — verbatim original Engineering Brief followed by the approved authoritative amendments
- CALCULATIONS.md — calculation-engine scope, formulas, input rules and acceptance criteria
- PHASE_0_INSPECTION.md — repository inspection
- ARCHITECTURE.md, DATABASE.md, API.md
- SECURITY.md, DEPLOYMENT.md
- ROADMAP.md, DECISIONS.md
- CLAUDE.md — agent instructions

## Principles
Modular monolith; shared backend and frontend where practical; mandatory Google auth; no forced join; backend ownership enforcement; GitHub Pages static-only; no secrets in Git; report only checks actually executed.

## Security
Never commit credentials, API keys, Google OAuth secrets, Telegram tokens, database URLs, private user data or production configuration. Use safe dummy values in .env.example.

## License
No license selected; all rights reserved by default.
